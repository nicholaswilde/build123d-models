# :triangular_ruler: build123d Models :printer:

[![ci](https://img.shields.io/github/actions/workflow/status/nicholaswilde/build123d-models/ci.yml?label=ci&style=for-the-badge&branch=main&logo=github-actions)](https://github.com/nicholaswilde/build123d-models/actions/workflows/ci.yml)
[![task](https://img.shields.io/badge/Task-Enabled-brightgreen?style=for-the-badge&logo=task&logoColor=white)](https://taskfile.dev/#/)
[![license](https://img.shields.io/badge/License-Apache%202.0-blue?style=for-the-badge)](LICENSE)

Code-first, TDD-driven parametric 3D CAD solid models built with [build123d](https://github.com/gumyr/build123d) (Python + OpenCASCADE), tested with `pytest` and `trimesh`, and exported for 3D printing prototype services.

> [!IMPORTANT]
> **3D Printing Prototype Service Submission:** Always submit **STEP (`.step`)** files (`dist/<model_name>/<model_name>.step`) to prototype services (e.g., JLCPCB, PCBWay, Craftcloud, Xometry, Protolabs) to preserve exact B-Rep geometry and millimeter units without mesh faceting. STL and 3MF exports are also generated for local slicers and mesh-based DFM checks.

## :sparkles: Features

- Parametric `build123d` solid models organized one package per part under `models/<model_name>/`
- Geometry, bounding-box, watertight manifold, and assembly-interference assertions in `tests/helpers.py`
- One-command export to **STEP** (primary), high-res **STL**, and **3MF** via `scripts/export.py`
- Dual local browser CAD previewers (`build123d-ocp-preview` / `ocp123d` and `yacv-server`)
- Project-level Python dependency management with `uv` and task automation with `go-task`

## :rocket: Quick Start

```bash
task setup
task preview
task check
```

## :package: Models

| Model | Dimensions | Source |
| :--- | :--- | :--- |
| `example_bracket` | 60mm × 30mm × 6mm | [`models/example_bracket/`](models/example_bracket/) |

## :hammer_and_wrench: Workflow

Each model lives under `models/<model_name>/`:

```text
models/<model_name>/
├── __init__.py
├── model.py       # Exposes build(...) -> Part | Compound (mm units)
└── test_model.py  # Validates solid, bounding box, manifold mesh, and clearances
```

### Task Commands

| Command | Description |
| :--- | :--- |
| `task setup` | Sync dependencies via `uv sync --all-groups` and link global agent rules |
| `task lint` | Run `ruff`, `rumdl`, `yamllint-rs`, and `taplo` checks |
| `task lint:fix` | Auto-fix Python, Markdown, and TOML formatting issues |
| `task test` | Run full geometry, DFM, and tooling `pytest` suite |
| `task test:model MODEL=<name>` | Run tests for a single model |
| `task preview MODEL=<name>` | Live browser preview via `ocp123d` (default: `example_bracket`) |
| `task preview:yacv MODEL=<name>` | Browser preview via `yacv-server` |
| `task export` | Export STEP, STL, and 3MF for all discovered models to `dist/` |
| `task export -- <name>` | Export a specific model |
| `task llms` | Regenerate `llms-full.txt` from `llms.txt` and Markdown docs |
| `task check` | Run full local verification (`lint` + `test` + `export`) |
| `task clean` | Remove `dist/` and local test/lint caches |

## :computer: Local Browser Preview

Two local viewers are supported:

- **`build123d-ocp-preview` (`ocp123d`)** *(default)* — persistent `ocp_vscode` viewer at `http://127.0.0.1:3939/viewer` with hot reload:

  ```bash
  task preview MODEL=example_bracket
  # or explicitly:
  task preview:ocp MODEL=example_bracket
  ```

- **`yacv-server`** *(Yet Another CAD Viewer)* — GLTF/OCP browser viewer with entity inspection, measurements, and clipping planes:

  ```bash
  task preview:yacv MODEL=example_bracket
  ```

## :robot: AI Agent Context

- [`llms.txt`](llms.txt) — curated repository index for AI agents
- [`llms-full.txt`](llms-full.txt) — generated single-file bundle of `llms.txt` and project docs (`task llms`)
- [`AGENTS.md`](AGENTS.md) — repository rules, tooling standards, and modeling workflow

## :handshake: Contributing

1. Add or update models under `models/<model_name>/` following the `model.py` + `test_model.py` pattern.
2. Keep all dimensions in millimeters with FDM/SLA DFM tolerances and manifold tests passing.
3. Run `task check` before opening a pull request; never commit `dist/`, `.venv/`, or raw `.step`/`.stl`/`.3mf` files.

## :balance_scale: License

​[Apache License 2.0](LICENSE)

## :writing_hand: Author

​This project was started in 2026 by [Nicholas Wilde][2].

[2]: <https://github.com/nicholaswilde/>
