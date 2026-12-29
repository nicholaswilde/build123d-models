# :triangular_ruler: build123d Models

Code-first, TDD-driven parametric 3D CAD solid models built with [build123d](https://github.com/gumyr/build123d) (Python + OpenCASCADE), tested with `pytest` and `trimesh`, managed with `uv`, automated with [Taskfile](https://taskfile.dev/), and exported for 3D printing prototype services.

!!! important "3D Printing Prototype Service Submission"

    Always submit **STEP (`.step`)** files (`dist/<model_name>/<model_name>.step`) to prototype services (e.g., JLCPCB, PCBWay, Craftcloud, Xometry, Protolabs) to preserve exact B-Rep geometry and millimeter units without mesh faceting. STL and 3MF exports are also generated for local slicers and mesh-based DFM checks.

## :sparkles: Features

- **Parametric CAD Packages:** One package per part under `models/<model_name>/` exposing `build(...) -> Part | Compound` in millimeters.
- **Automated Quality Gates:** Solid validity, bounding-box, watertight manifold, and assembly-interference assertions in `tests/helpers.py`, plus `ruff`, `rumdl`, `yamllint-rs`, and `taplo`.
- **One-Command Exports:** Export **STEP** (primary), high-res **STL**, and **3MF** via `scripts/export.py`.
- **Dual Local Previewers:** Live browser CAD inspection via `ocp_viewer` and `yacv-server`.

## :package: Models

| Model | Dimensions | Description |
| :--- | :--- | :--- |
| [Example Bracket](models/example_bracket.md) | 60mm × 30mm × 6mm | Parametric mounting bracket with two M4 clearance holes and filleted corners |
| [Zigbee Garland Enclosure](models/zigbee_garland_enclosure.md) | 60.5mm × 51.2mm × 43.2mm | 3-part screw-on enclosure for `zigbee-garland-controller` PCB and `103450` LiPo battery |

Each model page includes tabbed static projections (Isometric, Top, Front), downloadable STEP/3MF/STL exports, and an embedded interactive 3D viewer.

You can also browse all models together in the [full interactive viewer](viewer/index.html).

## :file_folder: Repository Structure

```text
models/<model_name>/
├── __init__.py
├── model.py       # Exposes build(...) -> Part | Compound (mm units)
└── test_model.py  # Validates solid, bounding box, manifold mesh, and clearances
docs/              # Zensical documentation site with per-model pages
scripts/           # Export, preview, and docs-asset automation scripts
tests/helpers.py   # Shared geometry, manifold, and interference assertions
```

## :rocket: Quick Start

```bash
task setup
task preview
task check
# Or serve this documentation site locally:
task docs:serve
```

See [Workflow](workflow.md) for the full TDD workflow, task reference, local preview options, and CI details.
