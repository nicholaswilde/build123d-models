from pathlib import Path

import pytest
from build123d import Box, Pos

from scripts.export import discover_models, export_model
from tests.helpers import assert_bounding_box, assert_no_interference


def test_assert_bounding_box_fails_out_of_range() -> None:
    part = Box(10.0, 20.0, 30.0)
    with pytest.raises(AssertionError, match="X size"):
        assert_bounding_box(part, x=(1.0, 5.0))
    with pytest.raises(AssertionError, match="Y size"):
        assert_bounding_box(part, y=(25.0, 30.0))
    with pytest.raises(AssertionError, match="Z size"):
        assert_bounding_box(part, z=(1.0, 10.0))


def test_assert_no_interference() -> None:
    part_a = Box(10.0, 10.0, 10.0)
    separated = Pos(20.0, 0.0, 0.0) * Box(10.0, 10.0, 10.0)
    overlapping = Pos(5.0, 0.0, 0.0) * Box(10.0, 10.0, 10.0)

    assert_no_interference(part_a, separated)
    with pytest.raises(AssertionError, match="Assembly interference detected"):
        assert_no_interference(part_a, overlapping)


def test_discover_models_includes_example_bracket() -> None:
    assert "example_bracket" in discover_models()


def test_export_model_writes_artifacts(tmp_path: Path) -> None:
    out_dir = export_model("example_bracket", dist_dir=tmp_path)
    assert out_dir == tmp_path / "example_bracket"
    for ext in ("step", "stl", "3mf"):
        artifact = out_dir / f"example_bracket.{ext}"
        assert artifact.is_file()
        assert artifact.stat().st_size > 0


def test_export_model_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="does_not_exist"):
        export_model("does_not_exist", dist_dir=tmp_path)
