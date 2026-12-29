import json
import socket
import struct
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest
from build123d import Box, Pos

from scripts.export import discover_models, export_model
from scripts.prepare_docs_assets import prepare_docs_assets
from scripts.preview import load_model, render_ocp, wait_for_port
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


def test_preview_load_model_missing_raises() -> None:
    with pytest.raises(FileNotFoundError, match="does_not_exist"):
        load_model("does_not_exist")


def test_prepare_docs_assets_generates_outputs(tmp_path: Path) -> None:
    models_src = Path(__file__).resolve().parent.parent / "models" / "example_bracket"
    models_tmp = tmp_path / "models"
    models_tmp.mkdir()
    (models_tmp / "example_bracket").symlink_to(models_src, target_is_directory=True)
    export_model("example_bracket", dist_dir=tmp_path / "dist")

    prepared = prepare_docs_assets(tmp_path)
    assert "example_bracket" in prepared

    assets_dir = tmp_path / "docs" / "assets" / "models" / "example_bracket"
    for filename in (
        "iso.svg",
        "top.svg",
        "front.svg",
        "example_bracket.step",
        "example_bracket.stl",
        "example_bracket.3mf",
    ):
        artifact = assets_dir / filename
        assert artifact.is_file()
        assert artifact.stat().st_size > 0

    viewer_dir = tmp_path / "docs" / "viewer"
    for rel in (
        "index.html",
        "example_bracket.html",
        "models/example_bracket/example_bracket.glb",
    ):
        artifact = viewer_dir / rel
        assert artifact.is_file()
        assert artifact.stat().st_size > 0

    glb_bytes = (viewer_dir / "models/example_bracket/example_bracket.glb").read_bytes()
    chunk_len, _chunk_type = struct.unpack("<II", glb_bytes[12:20])
    glb_json = json.loads(glb_bytes[20 : 20 + chunk_len].decode("utf-8"))
    materials = glb_json.get("materials", [])
    assert len(materials) >= 1
    pbr = materials[0]["pbrMetallicRoughness"]
    assert pbr["baseColorFactor"] != [1.0, 1.0, 1.0, 1.0]
    assert pbr["metallicFactor"] < 0.5
    assert pbr["roughnessFactor"] >= 0.5

    for page in ("example_bracket.html", "index.html"):
        html_text = (viewer_dir / page).read_text(encoding="utf-8")
        assert "prefers-color-scheme: dark" in html_text
        assert "#1e1e2e" in html_text


def test_prepare_docs_assets_missing_dist_raises(tmp_path: Path) -> None:
    models_src = Path(__file__).resolve().parent.parent / "models" / "example_bracket"
    models_tmp = tmp_path / "models"
    models_tmp.mkdir()
    (models_tmp / "example_bracket").symlink_to(models_src, target_is_directory=True)
    with pytest.raises(FileNotFoundError, match=r"example_bracket\.step"):
        prepare_docs_assets(tmp_path)


def test_preview_ocp_viewer_smoke() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    proc = subprocess.Popen(
        [sys.executable, "-u", "-m", "ocp_viewer", "--host", "127.0.0.1", "--port", str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        assert wait_for_port("127.0.0.1", port, timeout=10.0)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2.0) as resp:
            assert resp.status == 200
        render_ocp("example_bracket", port)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
