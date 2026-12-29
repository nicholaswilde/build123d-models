#!/usr/bin/env python3
import argparse
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from importlib import import_module
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
sys.path.insert(0, str(ROOT))


def load_model(model_name: str) -> Any:
    model_file = MODELS_DIR / model_name / "model.py"
    if not model_file.exists():
        raise FileNotFoundError(f"Model {model_name!r} not found at {model_file}")
    module = import_module(f"models.{model_name}.model")
    return module.build()


def render_ocp(model_name: str, port: int) -> None:
    from ocp_viewer import Camera, set_port, show

    shape = load_model(model_name)
    set_port(port)
    show(shape, names=[model_name], reset_camera=Camera.KEEP)


def wait_for_port(host: str, port: int, timeout: float = 10.0) -> bool:
    check_host = "127.0.0.1" if host == "0.0.0.0" else host
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.1)
            if sock.connect_ex((check_host, port)) == 0:
                return True
        time.sleep(0.1)
    return False


def _snapshot_mtimes(directory: Path) -> dict[Path, int]:
    return {p: p.stat().st_mtime_ns for p in directory.rglob("*.py") if p.is_file()}


def _run_render_subprocess(model_name: str, port: int) -> None:
    env = {**os.environ, "VIEWER": "ocp", "MODEL": model_name, "PORT": str(port)}
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--render"],
        env=env,
        check=False,
    )
    print(f"[preview] Rendered {model_name} (exit {result.returncode})", flush=True)


def _stream_output(proc: subprocess.Popen[str], browser_connected: threading.Event) -> None:
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
        if "Browser as viewer client registered" in line:
            browser_connected.set()


def _serve_ocp(model_name: str, host: str, port: int) -> None:
    model_file = MODELS_DIR / model_name / "model.py"
    if not model_file.exists():
        raise FileNotFoundError(f"Model {model_name!r} not found at {model_file}")

    stop = threading.Event()

    def _handle_stop(signum: int, frame: object) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    browser_connected = threading.Event()
    print(f"[preview] Starting ocp_viewer on http://{host}:{port}", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-m", "ocp_viewer", "--host", host, "--port", str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    reader = threading.Thread(
        target=_stream_output,
        args=(proc, browser_connected),
        daemon=True,
    )
    reader.start()

    try:
        if proc.poll() is not None or not wait_for_port(host, port):
            raise RuntimeError(f"ocp_viewer failed to start on {host}:{port}")

        _run_render_subprocess(model_name, port)

        # ponytail: mtime poll over watchdog -> switch to watchdog if models/ grows huge
        mtimes = _snapshot_mtimes(MODELS_DIR)
        print(f"[preview] Watching {MODELS_DIR} (Ctrl+C to stop)", flush=True)
        while proc.poll() is None and not stop.wait(0.4):
            current = _snapshot_mtimes(MODELS_DIR)
            if current != mtimes:
                mtimes = current
                print("[preview] Change detected, reloading...", flush=True)
                _run_render_subprocess(model_name, port)
            elif browser_connected.is_set():
                browser_connected.clear()
                _run_render_subprocess(model_name, port)
        if stop.is_set():
            print("\n[preview] Stopping ocp_viewer", flush=True)
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        reader.join(timeout=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Local browser preview for build123d models.")
    parser.add_argument("--render", action="store_true", help="Send model once to running server.")
    args = parser.parse_args()

    model_name = os.environ.get("MODEL", "example_bracket")
    viewer = os.environ.get("VIEWER", "ocp").lower()
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "3939"))

    if viewer == "yacv":
        from yacv_server import show as yacv_show

        yacv_show(load_model(model_name), names=[model_name])
    elif viewer == "ocp":
        if args.render:
            render_ocp(model_name, port)
        else:
            _serve_ocp(model_name, host, port)
    else:
        raise ValueError(f"Unsupported VIEWER={viewer!r}; expected 'ocp' or 'yacv'")


if __name__ == "__main__":
    main()
