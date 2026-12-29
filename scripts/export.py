#!/usr/bin/env python3
import sys
from importlib import import_module
from pathlib import Path

from build123d import Mesher, export_step, export_stl

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
DIST_DIR = ROOT / "dist"


def discover_models() -> list[str]:
    return sorted(
        p.name
        for p in MODELS_DIR.iterdir()
        if p.is_dir() and (p / "model.py").exists() and not p.name.startswith("_")
    )


def export_model(name: str, dist_dir: Path = DIST_DIR) -> Path:
    model_file = MODELS_DIR / name / "model.py"
    if not model_file.exists():
        raise FileNotFoundError(f"Model {name!r} not found at {model_file}")

    module = import_module(f"models.{name}.model")
    shape = module.build()

    out_dir = dist_dir / name
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. STEP — primary submission format for 3D printing prototype services
    export_step(shape, str(out_dir / f"{name}.step"))

    # 2. High-res STL (for local slicers or services that require mesh input)
    export_stl(
        shape,
        str(out_dir / f"{name}.stl"),
        tolerance=0.01,
        angular_tolerance=0.1,
    )

    # 3. 3MF via Mesher
    mesher = Mesher()
    mesher.add_shape(shape)
    mesher.write(str(out_dir / f"{name}.3mf"))

    print(f"Exported {name} -> {out_dir} (submit {name}.step to 3D print services)")
    return out_dir


def main() -> None:
    sys.path.insert(0, str(ROOT))
    targets = sys.argv[1:] or discover_models()
    for name in targets:
        export_model(name)


if __name__ == "__main__":
    main()
