import io
import json
import signal
import socket
import struct
import subprocess
import sys
import threading
import types
import urllib.request
from pathlib import Path

import pytest
from build123d import Box, Compound, Pos

from scripts import export as export_mod
from scripts import prepare_docs_assets as docs_assets_mod
from scripts import preview as preview_mod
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
    stale_asset = tmp_path / "docs" / "assets" / "models" / "stale.txt"
    stale_asset.parent.mkdir(parents=True)
    stale_asset.write_text("stale", encoding="utf-8")
    stale_viewer = tmp_path / "docs" / "viewer" / "stale.html"
    stale_viewer.parent.mkdir(parents=True)
    stale_viewer.write_text("stale", encoding="utf-8")

    prepared = prepare_docs_assets(tmp_path)
    assert "example_bracket" in prepared
    assert not stale_asset.exists()
    assert not stale_viewer.exists()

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


def test_export_main_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(export_mod, "export_model", lambda name: calls.append(name))
    monkeypatch.setattr(export_mod, "discover_models", lambda: ["alpha", "beta"])

    monkeypatch.setattr(sys, "argv", ["export.py", "example_bracket"])
    export_mod.main()
    assert calls == ["example_bracket"]

    calls.clear()
    monkeypatch.setattr(sys, "argv", ["export.py"])
    export_mod.main()
    assert calls == ["alpha", "beta"]


def test_prepare_docs_assets_edge_cases(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert docs_assets_mod.discover_models(tmp_path / "missing") == []

    compound = Compound(children=[Box(5.0, 5.0, 5.0), Box(3.0, 3.0, 3.0)])
    docs_assets_mod._ensure_shape_colors(compound)
    for child in compound.children:
        assert child.color is not None

    bad_header = tmp_path / "bad.glb"
    bad_header.write_bytes(b"not-a-glb")
    with pytest.raises(ValueError, match="Invalid GLB header"):
        docs_assets_mod._patch_glb_materials(bad_header)

    bad_chunk = tmp_path / "bad_chunk.glb"
    bad_chunk.write_bytes(struct.pack("<4sII", b"glTF", 2, 20) + struct.pack("<II", 0, 0x004E4942))
    with pytest.raises(ValueError, match="Expected JSON chunk first"):
        docs_assets_mod._patch_glb_materials(bad_chunk)

    (tmp_path / "models").mkdir()
    with pytest.raises(FileNotFoundError, match=r"No models with model\.py found"):
        prepare_docs_assets(tmp_path)

    monkeypatch.setattr(docs_assets_mod, "prepare_docs_assets", lambda _root: ["example_bracket"])
    assert docs_assets_mod.main(["--root", str(tmp_path)]) == 0
    assert "Prepared docs assets and viewers for 1 model(s): example_bracket" in (
        capsys.readouterr().out
    )

    def _raise_missing(_root: Path) -> list[str]:
        raise FileNotFoundError("missing")

    monkeypatch.setattr(docs_assets_mod, "prepare_docs_assets", _raise_missing)
    assert docs_assets_mod.main(["--root", str(tmp_path)]) == 1
    assert "error: missing" in capsys.readouterr().err


def test_preview_helpers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        unused_port = sock.getsockname()[1]
    assert wait_for_port("0.0.0.0", unused_port, timeout=0.05) is False

    py_file = tmp_path / "part.py"
    py_file.write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("ignore\n", encoding="utf-8")
    mtimes = preview_mod._snapshot_mtimes(tmp_path)
    assert list(mtimes.keys()) == [py_file]
    assert isinstance(mtimes[py_file], int)

    captured: dict[str, object] = {}

    def _fake_run(
        cmd: list[str], env: dict[str, str], check: bool
    ) -> subprocess.CompletedProcess[str]:
        captured["cmd"] = cmd
        captured["env"] = env
        captured["check"] = check
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(preview_mod.subprocess, "run", _fake_run)
    preview_mod._run_render_subprocess("example_bracket", 4123)
    assert "--render" in captured["cmd"]  # type: ignore[operator]
    assert captured["check"] is False
    env = captured["env"]
    assert isinstance(env, dict)
    assert env["VIEWER"] == "ocp"
    assert env["MODEL"] == "example_bracket"
    assert env["PORT"] == "4123"
    assert "Rendered example_bracket (exit 0)" in capsys.readouterr().out

    event = threading.Event()
    fake_proc = types.SimpleNamespace(
        stdout=io.StringIO("boot\nBrowser as viewer client registered\n")
    )
    preview_mod._stream_output(fake_proc, event)  # type: ignore[arg-type]
    assert event.is_set()
    assert "boot" in capsys.readouterr().out


def test_preview_serve_ocp_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(FileNotFoundError, match="does_not_exist"):
        preview_mod._serve_ocp("does_not_exist", "127.0.0.1", 3939)

    monkeypatch.setattr(preview_mod.signal, "signal", lambda _sig, _handler: None)

    class _FakeProc:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.stdout = io.StringIO("")
            self.terminated = False
            self.killed = False
            self._wait_calls = 0

        def poll(self) -> int | None:
            return None

        def terminate(self) -> None:
            self.terminated = True

        def kill(self) -> None:
            self.killed = True

        def wait(self, timeout: float | None = None) -> int:
            self._wait_calls += 1
            if self._wait_calls == 1:
                raise subprocess.TimeoutExpired(cmd="ocp_viewer", timeout=timeout or 5)
            return 0

    proc_holder: list[_FakeProc] = []

    def _make_proc(*args: object, **kwargs: object) -> _FakeProc:
        proc = _FakeProc(*args, **kwargs)
        proc_holder.append(proc)
        return proc

    monkeypatch.setattr(preview_mod.subprocess, "Popen", _make_proc)
    monkeypatch.setattr(preview_mod, "wait_for_port", lambda *_args, **_kwargs: False)

    with pytest.raises(RuntimeError, match="ocp_viewer failed to start"):
        preview_mod._serve_ocp("example_bracket", "127.0.0.1", 3939)
    assert len(proc_holder) == 1
    assert proc_holder[0].terminated is True
    assert proc_holder[0].killed is True


def test_preview_serve_ocp_watch_and_stop(monkeypatch: pytest.MonkeyPatch) -> None:
    handlers: dict[int, object] = {}
    monkeypatch.setattr(
        preview_mod.signal,
        "signal",
        lambda sig, handler: handlers.__setitem__(int(sig), handler),
    )

    real_event = threading.Event
    events: list[threading.Event] = []

    class _InstantWaitEvent:
        def __init__(self) -> None:
            self._inner = real_event()
            events.append(self._inner)

        def is_set(self) -> bool:
            return self._inner.is_set()

        def set(self) -> None:
            self._inner.set()

        def clear(self) -> None:
            self._inner.clear()

        def wait(self, _timeout: float | None = None) -> bool:
            return self._inner.is_set()

    class _SyncThread:
        def __init__(
            self,
            target: object,
            args: tuple[object, ...] = (),
            daemon: bool = False,
        ) -> None:
            self._target = target
            self._args = args
            self.daemon = daemon

        def start(self) -> None:
            assert callable(self._target)
            self._target(*self._args)

        def join(self, timeout: float | None = None) -> None:
            return None

    class _FakeProc:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.stdout = io.StringIO("Browser as viewer client registered\n")
            self.terminated = False

        def poll(self) -> int | None:
            return None

        def terminate(self) -> None:
            self.terminated = True

        def wait(self, timeout: float | None = None) -> int:
            return 0

    proc_holder: list[_FakeProc] = []

    def _make_proc(*args: object, **kwargs: object) -> _FakeProc:
        proc = _FakeProc(*args, **kwargs)
        proc_holder.append(proc)
        return proc

    render_calls: list[tuple[str, int]] = []
    snapshots = iter(
        [
            {Path("a.py"): 1},
            {Path("a.py"): 2},
            {Path("a.py"): 2},
            {Path("a.py"): 2},
        ]
    )

    def _next_snapshot(_dir: Path) -> dict[Path, int]:
        snap = next(snapshots)
        if not hasattr(_next_snapshot, "calls"):
            _next_snapshot.calls = 0  # type: ignore[attr-defined]
        _next_snapshot.calls += 1  # type: ignore[attr-defined]
        if _next_snapshot.calls == 4:  # type: ignore[attr-defined]
            handler = handlers[int(signal.SIGINT)]
            assert callable(handler)
            handler(signal.SIGINT, None)
        return snap

    monkeypatch.setattr(preview_mod.threading, "Event", _InstantWaitEvent)
    monkeypatch.setattr(preview_mod.threading, "Thread", _SyncThread)
    monkeypatch.setattr(preview_mod.subprocess, "Popen", _make_proc)
    monkeypatch.setattr(preview_mod, "wait_for_port", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(
        preview_mod,
        "_run_render_subprocess",
        lambda name, port: render_calls.append((name, port)),
    )
    monkeypatch.setattr(preview_mod, "_snapshot_mtimes", _next_snapshot)

    preview_mod._serve_ocp("example_bracket", "127.0.0.1", 4000)
    assert render_calls == [
        ("example_bracket", 4000),
        ("example_bracket", 4000),
        ("example_bracket", 4000),
    ]
    assert proc_holder[0].terminated is True


def test_preview_main_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[object, ...]] = []
    stub_yacv = types.ModuleType("yacv_server")
    stub_yacv.show = lambda shape, names: calls.append(("yacv", shape, names))  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yacv_server", stub_yacv)
    monkeypatch.setattr(preview_mod, "load_model", lambda name: f"shape:{name}")
    monkeypatch.setattr(preview_mod, "render_ocp", lambda m, p: calls.append(("render", m, p)))
    monkeypatch.setattr(preview_mod, "_serve_ocp", lambda m, h, p: calls.append(("serve", m, h, p)))

    monkeypatch.setenv("MODEL", "example_bracket")
    monkeypatch.setenv("HOST", "127.0.0.1")
    monkeypatch.setenv("PORT", "4242")

    monkeypatch.setenv("VIEWER", "yacv")
    monkeypatch.setattr(sys, "argv", ["preview.py"])
    preview_mod.main()

    monkeypatch.setenv("VIEWER", "ocp")
    monkeypatch.setattr(sys, "argv", ["preview.py", "--render"])
    preview_mod.main()

    monkeypatch.setattr(sys, "argv", ["preview.py"])
    preview_mod.main()

    assert calls == [
        ("yacv", "shape:example_bracket", ["example_bracket"]),
        ("render", "example_bracket", 4242),
        ("serve", "example_bracket", "127.0.0.1", 4242),
    ]

    monkeypatch.setenv("VIEWER", "invalid")
    with pytest.raises(ValueError, match="Unsupported VIEWER"):
        preview_mod.main()
