#!/usr/bin/env python3
"""Prepare static CAD projections, downloadable exports, and interactive 3D viewers for Zensical."""

from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
from importlib import import_module
from pathlib import Path

from build123d import Compound, ExportSVG, LineType, Part, export_gltf

ROOT = Path(__file__).resolve().parent.parent
MODEL_EXPORT_EXTS = ("step", "stl", "3mf")
MODEL_VIEWER_CDN = "https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"


def discover_models(models_dir: Path) -> list[str]:
    """Return sorted model directory names containing model.py."""
    if not models_dir.is_dir():
        return []
    return sorted(
        entry.name
        for entry in models_dir.iterdir()
        if entry.is_dir() and (entry / "model.py").is_file() and not entry.name.startswith("_")
    )


def _serialize_js_value(value: object) -> str:
    return (
        json.dumps(value)
        .replace("<", "\\u003c")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_projection_svgs(shape: Part | Compound, out_dir: Path) -> None:
    """Render isometric, top, and front hidden-line SVG projections for a solid."""
    bb = shape.bounding_box()
    cx, cy, cz = bb.center().X, bb.center().Y, bb.center().Z
    dist = max(bb.size.X, bb.size.Y, bb.size.Z, 10.0) * 10.0

    views = (
        ("iso.svg", (cx + dist, cy - dist, cz + dist), (0, 0, 1)),
        ("top.svg", (cx, cy, cz + dist), (0, 1, 0)),
        ("front.svg", (cx, cy - dist, cz), (0, 0, 1)),
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    for filename, origin, up in views:
        visible, hidden = shape.project_to_viewport(origin, viewport_up=up, look_at=(cx, cy, cz))
        exporter = ExportSVG(margin=4)
        exporter.add_layer("Visible", line_weight=0.35)
        exporter.add_layer("Hidden", line_weight=0.2, line_type=LineType.HIDDEN)
        exporter.add_shape(visible, layer="Visible")
        exporter.add_shape(hidden, layer="Hidden")
        exporter.write(str(out_dir / filename))


def build_model_viewer_html(model_name: str) -> str:
    """Return a standalone HTML page embedding <model-viewer> for a single model."""
    escaped_name = html.escape(model_name)
    attr_name = html.escape(model_name, quote=True)
    glb_src = f"./models/{attr_name}/{attr_name}.glb"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escaped_name} — build123d-models</title>
  <script type="module" src="{MODEL_VIEWER_CDN}"></script>
  <style>
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      background: #f4f6f8;
      overflow: hidden;
    }}
    model-viewer {{
      width: 100vw;
      height: 100vh;
      display: block;
    }}
  </style>
</head>
<body>
  <model-viewer
    src="{glb_src}"
    alt="{escaped_name} 3D model"
    camera-controls
    auto-rotate
    shadow-intensity="1"
    environment-image="neutral"
    exposure="0.9"
    touch-action="pan-y"
  ></model-viewer>
</body>
</html>
"""


def build_index_viewer_html(model_names: list[str]) -> str:
    """Return a standalone multi-model interactive 3D viewer page."""
    first = model_names[0]
    first_escaped = html.escape(first)
    first_src = f"./models/{html.escape(first, quote=True)}/{html.escape(first, quote=True)}.glb"
    options = "\n".join(
        f'        <option value="{html.escape(name, quote=True)}">{html.escape(name)}</option>'
        for name in model_names
    )
    models_js = _serialize_js_value(model_names)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Interactive 3D Viewer — build123d-models</title>
  <script type="module" src="{MODEL_VIEWER_CDN}"></script>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      background: #f4f6f8;
      font-family: system-ui, -apple-system, sans-serif;
      display: flex;
      flex-direction: column;
    }}
    header {{
      display: flex;
      align-items: center;
      gap: 0.75rem;
      padding: 0.6rem 1rem;
      background: #1e1e2e;
      color: #cdd6f4;
      border-bottom: 1px solid #313244;
    }}
    label {{
      font-size: 0.9rem;
      font-weight: 600;
    }}
    select {{
      padding: 0.35rem 0.6rem;
      border-radius: 4px;
      border: 1px solid #45475a;
      background: #313244;
      color: #cdd6f4;
      font-size: 0.9rem;
    }}
    model-viewer {{
      flex: 1;
      width: 100%;
      min-height: 0;
      display: block;
    }}
  </style>
</head>
<body>
  <header>
    <label for="model-select">Model:</label>
    <select id="model-select">
{options}
    </select>
  </header>
  <model-viewer
    id="viewer"
    src="{first_src}"
    alt="{first_escaped} 3D model"
    camera-controls
    auto-rotate
    shadow-intensity="1"
    environment-image="neutral"
    exposure="0.9"
    touch-action="pan-y"
  ></model-viewer>
  <script>
    const models = {models_js};
    const select = document.getElementById("model-select");
    const viewer = document.getElementById("viewer");
    select.addEventListener("change", () => {{
      const name = select.value;
      if (!models.includes(name)) return;
      viewer.src = `./models/${{name}}/${{name}}.glb`;
      viewer.alt = `${{name}} 3D model`;
      document.title = `${{name}} — build123d-models`;
    }});
  </script>
</body>
</html>
"""


def prepare_docs_assets(root_dir: Path) -> list[str]:
    """Generate projection SVGs, copy exports, and build interactive 3D viewers."""
    root_str = str(root_dir)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    models_dir = root_dir / "models"
    dist_dir = root_dir / "dist"
    docs_dir = root_dir / "docs"
    assets_out = docs_dir / "assets" / "models"
    viewer_out = docs_dir / "viewer"

    models = discover_models(models_dir)
    if not models:
        raise FileNotFoundError(f"No models with model.py found under {models_dir}")

    for name in models:
        for ext in MODEL_EXPORT_EXTS:
            required = dist_dir / name / f"{name}.{ext}"
            if not required.is_file():
                raise FileNotFoundError(
                    f"Missing {required}. Run 'uv run python scripts/export.py' first."
                )

    if assets_out.exists():
        shutil.rmtree(assets_out)
    if viewer_out.exists():
        shutil.rmtree(viewer_out)

    assets_out.mkdir(parents=True, exist_ok=True)
    viewer_out.mkdir(parents=True, exist_ok=True)

    for name in models:
        module = import_module(f"models.{name}.model")
        shape = module.build()

        model_assets = assets_out / name
        model_assets.mkdir(parents=True, exist_ok=True)
        render_projection_svgs(shape, model_assets)

        for ext in MODEL_EXPORT_EXTS:
            shutil.copy2(dist_dir / name / f"{name}.{ext}", model_assets / f"{name}.{ext}")

        model_glb_dir = viewer_out / "models" / name
        model_glb_dir.mkdir(parents=True, exist_ok=True)
        export_gltf(shape, str(model_glb_dir / f"{name}.glb"), binary=True)

        (viewer_out / f"{name}.html").write_text(
            build_model_viewer_html(name),
            encoding="utf-8",
        )

    (viewer_out / "index.html").write_text(
        build_index_viewer_html(models),
        encoding="utf-8",
    )
    return models


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Repository root directory",
    )
    args = parser.parse_args(argv)
    try:
        models = prepare_docs_assets(args.root.resolve())
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Prepared docs assets and viewers for {len(models)} model(s): {', '.join(models)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
