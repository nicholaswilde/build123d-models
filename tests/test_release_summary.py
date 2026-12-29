import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import release_summary
from scripts.export import MODELS_DIR, discover_models

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")


def test_infer_model_from_range() -> None:
    assert (
        release_summary.infer_model_from_range("example_bracket/v0.1.0..v0.2.0")
        == "example_bracket"
    )
    assert (
        release_summary.infer_model_from_range("zigbee_garland_enclosure/v1.0.0")
        == "zigbee_garland_enclosure"
    )
    assert release_summary.infer_model_from_range("v0.1.0..v0.2.0") is None


def test_resolve_range_shorthand_single_and_defaults() -> None:
    tags = [
        "example_bracket/v0.3.0",
        "example_bracket/v0.2.0",
        "example_bracket/v0.1.0",
    ]
    assert release_summary.resolve_range("example_bracket", "v0.1.0..v0.2.0", all_tags=tags) == (
        "example_bracket/v0.1.0..example_bracket/v0.2.0",
        "example_bracket/v0.2.0",
    )
    assert release_summary.resolve_range(
        "example_bracket", "example_bracket/v0.2.0", all_tags=tags
    ) == (
        "example_bracket/v0.1.0..example_bracket/v0.2.0",
        "example_bracket/v0.2.0",
    )
    assert release_summary.resolve_range("example_bracket", "v0.1.0", all_tags=tags) == (
        "example_bracket/v0.1.0",
        "example_bracket/v0.1.0",
    )
    assert release_summary.resolve_range("example_bracket", "v0.1.0 to v0.3.0", all_tags=tags) == (
        "example_bracket/v0.1.0..example_bracket/v0.3.0",
        "example_bracket/v0.3.0",
    )
    assert release_summary.resolve_range("example_bracket", None, all_tags=tags) == (
        "example_bracket/v0.2.0..example_bracket/v0.3.0",
        "example_bracket/v0.3.0",
    )
    assert release_summary.resolve_range(
        "example_bracket", None, all_tags=["example_bracket/v0.1.0"]
    ) == ("example_bracket/v0.1.0", "example_bracket/v0.1.0")
    assert release_summary.resolve_range("example_bracket", None, all_tags=[]) == ("HEAD", "HEAD")


def test_categorization_and_skips_release_bump() -> None:
    commits = [
        ("chore(release): bump example_bracket to v0.2.0", ""),
        ("feat(example_bracket): add countersunk holes", ""),
        ("fix(example_bracket): increase wall thickness", ""),
        ("refactor(bracket): simplify fillet profile", ""),
        ("docs(example_bracket): document print settings", ""),
        ("chore(deps): update build123d", ""),
        ("conductor checkpoint", ""),
    ]
    out = release_summary.build_summary(
        commits,
        "example_bracket/v0.1.0..example_bracket/v0.2.0",
        "nicholaswilde/build123d-models",
    )
    assert "### 🚀 **New Features**\n\n- `example_bracket`: Add countersunk holes" in out
    assert "### 🐛 **Bug Fixes**\n\n- `example_bracket`: Increase wall thickness" in out
    assert "### ✨ **Improvements**\n\n- `bracket`: Simplify fillet profile" in out
    assert "### 📝 **Documentation**\n\n- `example_bracket`: Document print settings" in out
    assert "bump example_bracket" not in out
    assert "update build123d" not in out
    assert "conductor" not in out
    assert (
        "**Full Changelog**: https://github.com/nicholaswilde/build123d-models/"
        "compare/example_bracket/v0.1.0...example_bracket/v0.2.0" in out
    )


def test_ref_extraction_and_inline_merge() -> None:
    commits = [
        (
            "feat(model): add snap fit (#10)",
            "Closes #12\nSee https://github.com/nicholaswilde/build123d-models/pull/10",
        ),
        (
            "fix(model): adjust tolerance",
            "Fixes https://github.com/nicholaswilde/build123d-models/issues/14",
        ),
        ("chore(ci): update action (#20)", "Refs #21"),
    ]
    out = release_summary.build_summary(
        commits,
        "example_bracket/v0.1.0..example_bracket/v0.2.0",
        "nicholaswilde/build123d-models",
    )
    assert "- `model`: Add snap fit (#10, #12)" in out
    assert "- `model`: Adjust tolerance (#14)" in out
    assert "**Related Issues & PRs**: #20, #21" in out


def test_special_thanks_formatting() -> None:
    assert (
        release_summary.format_special_thanks("Alice", "test prints")
        == "Huge thanks to **Alice** for test prints!"
    )
    assert (
        release_summary.format_special_thanks("Huge thanks to **Bob** for review!")
        == "Huge thanks to **Bob** for review!"
    )
    out = release_summary.build_summary(
        [("feat(bracket): add rib", "")],
        "example_bracket/v0.1.0",
        "nicholaswilde/build123d-models",
        thanks="Alice",
        thanks_reason="fitment testing",
    )
    assert "### 🙏 **Special Thanks**\n\nHuge thanks to **Alice** for fitment testing!" in out
    assert (
        "**Full Changelog**: https://github.com/nicholaswilde/build123d-models/"
        "commits/example_bracket/v0.1.0" in out
    )


def test_empty_commits_fallback() -> None:
    out = release_summary.build_summary(
        [("chore(release): bump example_bracket to v0.1.0", "")],
        "HEAD",
        "nicholaswilde/build123d-models",
    )
    assert "_Initial release / maintenance update._" in out
    assert (
        "**Full Changelog**: https://github.com/nicholaswilde/build123d-models/commits/HEAD" in out
    )


def test_format_release_title_and_prerelease_detection() -> None:
    assert (
        release_summary.format_release_title("example_bracket/v1.2.3", "example_bracket")
        == "example_bracket v1.2.3"
    )
    assert (
        release_summary.format_release_title("my-bracket/v0.1.0-rc.1", "my-bracket")
        == "my-bracket v0.1.0-rc.1"
    )
    assert release_summary.is_prerelease_tag("my-bracket/v0.1.0") is False
    assert release_summary.is_prerelease_tag("my-bracket/v0.1.0-rc.1") is True


def test_read_default_model_env_and_dotenv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MODEL", raising=False)
    assert release_summary.read_default_model() is None

    (tmp_path / ".env").write_text('MODEL="example_bracket"\n', encoding="utf-8")
    assert release_summary.read_default_model() == "example_bracket"

    monkeypatch.setenv("MODEL", "zigbee_garland_enclosure")
    assert release_summary.read_default_model() == "zigbee_garland_enclosure"


def test_all_model_manifests_valid() -> None:
    models = discover_models()
    assert models
    for name in models:
        manifest_path = MODELS_DIR / name / "model.json"
        assert manifest_path.is_file(), f"Missing manifest: {manifest_path}"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert data["name"] == name
        assert SEMVER_RE.match(data["version"]), f"Invalid semver: {data['version']}"
        assert isinstance(data["description"], str) and data["description"].strip()


def test_git_helpers_and_slug(monkeypatch: pytest.MonkeyPatch) -> None:
    seen_cmds: list[list[str]] = []

    def _fake_output(cmd: list[str], text: bool = False) -> str:
        seen_cmds.append(cmd)
        assert text is True
        if cmd[:3] == ["git", "remote", "get-url"]:
            return "git@github.com:org/repo.git\n"
        if cmd[:3] == ["git", "tag", "-l"]:
            return "example_bracket/v0.2.0\n\nexample_bracket/v0.1.0\n"
        if cmd[:2] == ["git", "log"]:
            return "feat: add tab\x1fbody line\x1e   \x1e"
        return "ok\n"

    monkeypatch.setattr(release_summary.subprocess, "check_output", _fake_output)
    assert release_summary.run_cmd(["echo", "ok"]) == "ok"
    assert release_summary.get_repo_slug() == "org/repo"
    assert release_summary.list_model_tags("example_bracket") == [
        "example_bracket/v0.2.0",
        "example_bracket/v0.1.0",
    ]
    assert release_summary.resolve_range("example_bracket", None) == (
        "example_bracket/v0.1.0..example_bracket/v0.2.0",
        "example_bracket/v0.2.0",
    )
    assert release_summary.resolve_range("example_bracket", "HEAD", all_tags=[]) == ("HEAD", "HEAD")

    assert release_summary.parse_git_commits("HEAD") == [("feat: add tab", "body line")]
    assert release_summary.parse_git_commits("HEAD", paths=["models/a"]) == [
        ("feat: add tab", "body line")
    ]
    assert seen_cmds[-1][-2:] == ["--", "models/a"]

    monkeypatch.setattr(release_summary, "run_cmd", lambda _cmd: "https://github.com/acme/models")
    assert release_summary.get_repo_slug() == "acme/models"

    monkeypatch.setattr(release_summary, "run_cmd", lambda _cmd: "https://gitlab.com/acme/models")
    assert release_summary.get_repo_slug() == release_summary.DEFAULT_REPO_SLUG

    def _raise_git(_cmd: list[str]) -> str:
        raise subprocess.CalledProcessError(1, _cmd)

    monkeypatch.setattr(release_summary, "run_cmd", _raise_git)
    assert release_summary.get_repo_slug() == release_summary.DEFAULT_REPO_SLUG

    assert release_summary.infer_model_from_range(None) is None
    assert release_summary.infer_model_from_range("") is None
    assert release_summary.normalize_tag("   ", "example_bracket") == ""
    assert release_summary.format_special_thanks(None) is None
    assert release_summary.format_special_thanks("### Heading") == "### Heading"
    assert release_summary.format_special_thanks("Alice") == "Huge thanks to **Alice**!"

    out = release_summary.build_summary(
        [("non-conventional note (#42)", "")],
        "HEAD",
        "nicholaswilde/build123d-models",
    )
    assert "_Initial release / maintenance update._" in out
    assert "**Related Issues & PRs**: #42" in out

    assert (
        release_summary.format_release_title("example_bracket/custom", "example_bracket")
        == "example_bracket custom"
    )
    assert release_summary.format_release_title("plain", None) == "plain"
    assert release_summary.is_prerelease_tag("plain") is False


def test_release_summary_main_cli(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(release_summary, "read_default_model", lambda: None)
    monkeypatch.setattr(release_summary, "get_repo_slug", lambda: "org/repo")
    monkeypatch.setattr(sys, "argv", ["release_summary.py"])
    with pytest.raises(SystemExit) as exc:
        release_summary.main()
    assert exc.value.code == 1
    assert "Specify --model" in capsys.readouterr().err

    recorded_paths: list[list[str] | None] = []

    def _fake_parse(_git_range: str, paths: list[str] | None = None) -> list[tuple[str, str]]:
        recorded_paths.append(paths)
        return [("feat(model): add hole", "")]

    monkeypatch.setattr(release_summary, "parse_git_commits", _fake_parse)
    monkeypatch.setattr(
        release_summary,
        "resolve_range",
        lambda _model, raw: (raw or "HEAD", raw or "HEAD"),
    )

    out_file = tmp_path / "notes.md"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "release_summary.py",
            "--model",
            "example_bracket",
            "--dry-run",
            "--output",
            str(out_file),
        ],
    )
    release_summary.main()
    assert out_file.is_file()
    assert "Add hole" in out_file.read_text(encoding="utf-8")
    assert "Dry run summary output:" in capsys.readouterr().out
    assert recorded_paths[-1] == ["models/example_bracket", "docs/models/example_bracket.md"]

    monkeypatch.setattr(sys, "argv", ["release_summary.py", "--all-paths", "--dry-run"])
    release_summary.main()
    assert recorded_paths[-1] is None

    gh_calls: list[list[str]] = []
    tmp_files: list[str] = []

    def _fake_run_edit(cmd: list[str]) -> str:
        gh_calls.append(cmd)
        if "-F" in cmd:
            tmp_files.append(cmd[cmd.index("-F") + 1])
        return "https://github.com/org/repo/releases/tag/example_bracket/v0.2.0"

    monkeypatch.setattr(release_summary, "run_cmd", _fake_run_edit)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "release_summary.py",
            "--model",
            "example_bracket",
            "example_bracket/v0.2.0",
            "--draft",
            "--prerelease",
            "--latest",
        ],
    )
    release_summary.main()
    assert gh_calls[-1][:4] == ["gh", "release", "edit", "example_bracket/v0.2.0"]
    assert "--draft" in gh_calls[-1]
    assert "--prerelease" in gh_calls[-1]
    assert "--latest" in gh_calls[-1]
    assert tmp_files and not Path(tmp_files[-1]).exists()

    gh_calls.clear()

    def _fake_edit_then_create(cmd: list[str]) -> str:
        gh_calls.append(cmd)
        if "-F" in cmd:
            tmp_files.append(cmd[cmd.index("-F") + 1])
        if cmd[:3] == ["gh", "release", "edit"]:
            raise subprocess.CalledProcessError(1, cmd)
        return "https://github.com/org/repo/releases/tag/draft"

    monkeypatch.setattr(release_summary, "run_cmd", _fake_edit_then_create)
    monkeypatch.setattr(
        sys,
        "argv",
        ["release_summary.py", "--model", "example_bracket", "example_bracket/v0.2.0"],
    )
    release_summary.main()
    create_cmd = gh_calls[-1]
    assert create_cmd[:4] == ["gh", "release", "create", "example_bracket/v0.2.0"]
    assert "--draft" in create_cmd
    assert "--latest=false" in create_cmd
    assert "--prerelease" not in create_cmd
    assert not Path(tmp_files[-1]).exists()

    gh_calls.clear()
    monkeypatch.setattr(
        sys,
        "argv",
        ["release_summary.py", "--model", "example_bracket", "example_bracket/v0.2.0-rc.1"],
    )
    release_summary.main()
    pre_create_cmd = gh_calls[-1]
    assert pre_create_cmd[:4] == ["gh", "release", "create", "example_bracket/v0.2.0-rc.1"]
    assert "--prerelease" in pre_create_cmd
    assert not Path(tmp_files[-1]).exists()
