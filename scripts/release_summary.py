#!/usr/bin/env python3
"""Generate categorized per-model GitHub release notes from git history."""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys
import tempfile

DEFAULT_REPO_SLUG = "nicholaswilde/build123d-models"

REF_RE = re.compile(
    r"(?<![A-Za-z0-9_/])#(\d+)\b|https?://github\.com/[^/\s]+/[^/\s]+/(?:issues|pull)/(\d+)\b"
)
TRAILING_REFS_RE = re.compile(r"\s*\((#\d+(?:,\s*#\d+)*)\)$")
RELEASE_BUMP_RE = re.compile(r"^chore\(release\):", re.IGNORECASE)
TAG_RE = re.compile(r"^([^/\s]+)/v(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)$")
CONVENTIONAL_RE = re.compile(r"^(\w+)(\([^)]+\))?!?:\s*(.*)$")


def run_cmd(args: list[str]) -> str:
    return subprocess.check_output(args, text=True).strip()


def get_repo_slug() -> str:
    try:
        url = run_cmd(["git", "remote", "get-url", "origin"])
        m = re.search(r"github\.com[:/]([^/]+/[^/.]+)(?:\.git)?$", url)
        if m:
            return m.group(1)
    except Exception:
        pass
    return DEFAULT_REPO_SLUG


def read_default_model() -> str | None:
    env_model = os.environ.get("MODEL", "").strip()
    if env_model:
        return env_model
    env_file = pathlib.Path(".env")
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("MODEL="):
                return stripped.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def list_model_tags(model: str) -> list[str]:
    raw = run_cmd(["git", "tag", "-l", f"{model}/v*", "--sort=-v:refname"])
    return [t for t in raw.splitlines() if t]


def infer_model_from_range(raw_range: str | None) -> str | None:
    if not raw_range:
        return None
    normalized = raw_range.replace(" to ", "..").replace("...", "..")
    for part in normalized.split(".."):
        m = TAG_RE.match(part.strip())
        if m:
            return m.group(1)
    return None


def normalize_tag(token: str, model: str | None) -> str:
    token = token.strip()
    if not token:
        return token
    if model and re.match(r"^v\d+\.\d+\.\d+", token):
        return f"{model}/{token}"
    return token


def resolve_range(
    model: str | None,
    raw_range: str | None,
    all_tags: list[str] | None = None,
) -> tuple[str, str]:
    if all_tags is None:
        all_tags = list_model_tags(model) if model else []

    if raw_range:
        if " to " in raw_range:
            left, right = raw_range.split(" to ", 1)
            start = normalize_tag(left, model)
            end = normalize_tag(right, model)
            return f"{start}..{end}", end

        normalized = raw_range.replace("...", "..")
        if ".." in normalized:
            left, right = normalized.split("..", 1)
            start = normalize_tag(left, model)
            end = normalize_tag(right, model)
            return f"{start}..{end}", end

        target = normalize_tag(normalized, model)
        if target in all_tags:
            idx = all_tags.index(target)
            if idx + 1 < len(all_tags):
                return f"{all_tags[idx + 1]}..{target}", target
            return target, target
        return target, target

    if len(all_tags) >= 2:
        return f"{all_tags[1]}..{all_tags[0]}", all_tags[0]
    if len(all_tags) == 1:
        return all_tags[0], all_tags[0]
    return "HEAD", "HEAD"


def format_special_thanks(thanks: str | None, reason: str | None = None) -> str | None:
    if not thanks:
        return None
    thanks = thanks.strip()
    if thanks.startswith("###"):
        return thanks
    if thanks.startswith("Huge thanks") or "\n" in thanks:
        return thanks
    name = thanks.strip("*")
    if reason:
        reason = reason.strip()
        if not reason.endswith("!"):
            reason += "!"
        return f"Huge thanks to **{name}** for {reason}"
    return f"Huge thanks to **{name}**!"


def extract_refs(text: str | None) -> list[str]:
    refs: list[str] = []
    seen: set[str] = set()
    for m in REF_RE.finditer(text or ""):
        num = m.group(1) or m.group(2)
        ref = f"#{num}"
        if ref not in seen:
            seen.add(ref)
            refs.append(ref)
    return refs


def append_refs(msg: str, body: str) -> tuple[str, list[str]]:
    subject_refs = extract_refs(msg)
    body_refs = extract_refs(body)
    all_refs = list(dict.fromkeys(subject_refs + body_refs))
    extra_refs = [r for r in body_refs if r not in subject_refs]
    if extra_refs:
        m = TRAILING_REFS_RE.search(msg)
        if m:
            existing = [r.strip() for r in m.group(1).split(",")]
            merged = list(dict.fromkeys(existing + extra_refs))
            msg = f"{msg[: m.start()]} ({', '.join(merged)})"
        else:
            msg = f"{msg} ({', '.join(extra_refs)})"
    return msg, all_refs


def parse_git_commits(git_range: str, paths: list[str] | None = None) -> list[tuple[str, str]]:
    cmd = ["git", "log", "--pretty=format:%s%x1f%b%x1e", git_range]
    if paths:
        cmd.append("--")
        cmd.extend(paths)
    raw = subprocess.check_output(cmd, text=True)
    commits: list[tuple[str, str]] = []
    for record in raw.split("\x1e"):
        if not record.strip():
            continue
        subject, _, body = record.partition("\x1f")
        commits.append((subject.strip(), body.strip()))
    return commits


def build_summary(
    commits: list[tuple[str, str]],
    git_range: str,
    repo_slug: str,
    thanks: str | None = None,
    thanks_reason: str | None = None,
) -> str:
    sections: dict[str, list[str]] = {
        "feat": [],
        "fix": [],
        "improve": [],
        "docs": [],
    }
    all_range_refs: list[str] = []
    all_range_seen: set[str] = set()
    shown_refs: set[str] = set()

    for subject, body in commits:
        low_subject = subject.lower()
        if "conductor" in low_subject or "checkpoint" in low_subject:
            continue
        if RELEASE_BUMP_RE.match(subject):
            continue

        for ref in extract_refs(f"{subject}\n{body}"):
            if ref not in all_range_seen:
                all_range_seen.add(ref)
                all_range_refs.append(ref)

        match = CONVENTIONAL_RE.match(subject)
        if not match:
            continue

        type_str, scope, msg = match.groups()
        msg = msg.strip()
        msg = msg[0].upper() + msg[1:] if msg else msg
        msg, entry_refs = append_refs(msg, body)

        entry = f"- `{scope[1:-1]}`: {msg}" if scope else f"- {msg}"

        bucket: str | None = None
        if type_str == "feat":
            bucket = "feat"
        elif type_str == "fix":
            bucket = "fix"
        elif type_str in ("refactor", "perf", "style"):
            bucket = "improve"
        elif type_str == "docs":
            bucket = "docs"

        if bucket:
            sections[bucket].append(entry)
            shown_refs.update(entry_refs)

    summary: list[str] = []
    if sections["feat"]:
        summary.append("### 🚀 **New Features**\n\n" + "\n".join(sections["feat"]) + "\n")
    if sections["fix"]:
        summary.append("### 🐛 **Bug Fixes**\n\n" + "\n".join(sections["fix"]) + "\n")
    if sections["improve"]:
        summary.append("### ✨ **Improvements**\n\n" + "\n".join(sections["improve"]) + "\n")
    if sections["docs"]:
        summary.append("### 📝 **Documentation**\n\n" + "\n".join(sections["docs"]) + "\n")

    if not summary:
        summary.append("_Initial release / maintenance update._\n")

    thanks_entry = format_special_thanks(thanks, thanks_reason)
    if thanks_entry:
        summary.append(f"### 🙏 **Special Thanks**\n\n{thanks_entry}\n")

    unlisted_refs = [r for r in all_range_refs if r not in shown_refs]
    if unlisted_refs:
        summary.append(f"**Related Issues & PRs**: {', '.join(unlisted_refs)}\n")

    if ".." in git_range:
        url_range = git_range.replace("..", "...")
        summary.append(f"**Full Changelog**: https://github.com/{repo_slug}/compare/{url_range}\n")
    else:
        summary.append(f"**Full Changelog**: https://github.com/{repo_slug}/commits/{git_range}\n")

    return "\n".join(summary)


def format_release_title(target_tag: str, model: str | None) -> str:
    m = TAG_RE.match(target_tag)
    if m:
        return f"{m.group(1)} v{m.group(2)}"
    if model and target_tag.startswith(f"{model}/"):
        return f"{model} {target_tag[len(model) + 1 :]}"
    return target_tag


def is_prerelease_tag(target_tag: str) -> bool:
    m = TAG_RE.match(target_tag)
    if m:
        return "-" in m.group(2)
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate per-model release summary")
    parser.add_argument(
        "--model",
        default=None,
        help="Target model name (defaults to MODEL env/.env or inferred from tag)",
    )
    parser.add_argument(
        "range",
        nargs="*",
        default=None,
        help="Git tag/commit range (e.g. my_model/v0.1.0..v0.2.0 or 'v0.1.0 to v0.2.0')",
    )
    parser.add_argument(
        "--all-paths",
        action="store_true",
        help="Do not scope git log to models/<model> and docs/models/<model>.md",
    )
    parser.add_argument(
        "--thanks",
        "--special-thanks",
        dest="thanks",
        default=None,
        help="Person to thank or full thanks message",
    )
    parser.add_argument(
        "--for",
        "--reason",
        dest="thanks_reason",
        default=None,
        help="Reason or contribution to thank the person for",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Write generated markdown summary to file",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print summary without updating GitHub release",
    )
    parser.add_argument(
        "--draft",
        action="store_true",
        help="Mark the release as a draft when editing",
    )
    parser.add_argument(
        "--prerelease",
        action="store_true",
        help="Mark the release as a pre-release when editing",
    )
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Mark the release as latest when editing",
    )
    args = parser.parse_args()

    raw_range = " ".join(args.range).strip() if args.range else None
    model = args.model or infer_model_from_range(raw_range) or read_default_model()
    if not model and not args.all_paths:
        print(
            "Error: Specify --model <name>, set MODEL, or pass a <model>/vX.Y.Z tag range.",
            file=sys.stderr,
        )
        sys.exit(1)

    repo_slug = get_repo_slug()
    git_range, latest = resolve_range(model, raw_range)
    paths = None if args.all_paths or not model else [f"models/{model}", f"docs/models/{model}.md"]

    print(f"Using model: {model or 'all'}")
    print(f"Using range: {git_range}")
    if paths:
        print(f"Scoped paths: {', '.join(paths)}")

    commits = parse_git_commits(git_range, paths=paths)
    notes = build_summary(
        commits,
        git_range,
        repo_slug,
        thanks=args.thanks,
        thanks_reason=args.thanks_reason,
    )

    if args.output:
        pathlib.Path(args.output).write_text(notes, encoding="utf-8")
        print(f"Wrote release notes to {args.output}")

    if args.dry_run:
        print("Dry run summary output:\n")
        print(notes)
        return

    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as f:
            f.write(notes)
            tmp_path = f.name

        print(f"Updating GitHub release for {latest}...")
        edit_cmd = ["gh", "release", "edit", latest, "-F", tmp_path]
        if args.draft:
            edit_cmd.append("--draft")
        if args.prerelease:
            edit_cmd.append("--prerelease")
        if args.latest:
            edit_cmd.append("--latest")

        try:
            url = run_cmd(edit_cmd)
            print(f"Release updated: {url}")
        except subprocess.CalledProcessError as e:
            print(f"Failed to edit release ({e}), attempting to create draft release...")
            title = format_release_title(latest, model)
            create_cmd = [
                "gh",
                "release",
                "create",
                latest,
                "--draft",
                "--latest=false",
                "--title",
                title,
                "-F",
                tmp_path,
            ]
            if args.prerelease or is_prerelease_tag(latest):
                create_cmd.append("--prerelease")
            url = run_cmd(create_cmd)
            print(f"Draft release created: {url}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


if __name__ == "__main__":
    main()
