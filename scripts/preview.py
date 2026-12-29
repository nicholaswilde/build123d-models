#!/usr/bin/env python3
import os
import sys
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> None:
    model_name = os.environ.get("MODEL", "example_bracket")
    viewer = os.environ.get("VIEWER", "ocp").lower()

    module = import_module(f"models.{model_name}.model")
    shape = module.build()

    if viewer == "yacv":
        from yacv_server import show as yacv_show

        yacv_show(shape, names=[model_name])
    elif viewer == "ocp":
        from ocp_vscode import show as ocp_show

        ocp_show(shape, names=[model_name], reset_camera=False)
    else:
        raise ValueError(f"Unsupported VIEWER={viewer!r}; expected 'ocp' or 'yacv'")


if __name__ == "__main__":
    main()
