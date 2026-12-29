import json
import re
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
