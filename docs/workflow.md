# :hammer_and_wrench: Workflow

All models in this repository follow a Red -> Green -> Refactor TDD workflow with 3D printing DFM checks.

## :repeat: Model Development Loop

1. Create a package under `models/<model_name>/`:

    - `__init__.py` (empty)

    - `model.json` manifest (`name`, `version`, `description`) used for per-model releases

    - `model.py` exposing `build(...) -> Part | Compound` with typed millimeter parameters

    - `test_model.py` importing assertions from `tests/helpers.py` (`assert_valid_solid`, `assert_bounding_box`, `assert_print_ready_mesh`, and `assert_no_interference` for multi-part assemblies)

2. Follow 3D printing DFM tolerances:

    - All units in millimeters (mm)

    - Minimum wall thickness >= 1.2 mm (FDM) or >= 1.0 mm (SLA/MJF) unless specified

    - Add 0.2–0.3 mm radial clearance on mating/sliding fits and standard fastener clearance holes

    - Prefer `bd_warehouse` for printable threads and standard hardware

3. Run tests for the target model while implementing `model.py`:

    ```bash
    task test:model MODEL=example_bracket
    ```

4. Auto-fix Python, Markdown, and TOML formatting issues if needed:

    ```bash
    task lint:fix
    ```

5. Run the full verification gate (linters, tests, STEP/3MF/STL exports):

    ```bash
    task check
    ```

6. Add a model page at `docs/models/<model_name>.md`, register it in `zensical.toml`, and update `README.md`, `docs/index.md`, and `llms.txt` before building docs:

    ```bash
    task docs:build
    ```

## :computer: Local Browser Preview

Two local viewers are supported:

- **`ocp_viewer`** *(default)* — standalone OCP CAD browser viewer at `http://0.0.0.0:3939` with hot reload:

    ```bash
    task preview MODEL=example_bracket
    # or explicitly:
    task preview:ocp MODEL=example_bracket
    ```

- **`yacv-server`** *(Yet Another CAD Viewer)* — GLTF/OCP browser viewer with entity inspection, measurements, and clipping planes:

    ```bash
    task preview:yacv MODEL=example_bracket
    ```

## :gear: Task Reference

| Command | Description |
| :--- | :--- |
| `task setup` | Sync dependencies via `uv sync --all-groups` and link global agent rules |
| `task lint` | Run `ruff`, `rumdl`, `yamllint-rs`, and `taplo` checks |
| `task lint:fix` | Auto-fix Python, Markdown, and TOML formatting issues |
| `task test` | Run full geometry, DFM, and tooling `pytest` suite |
| `task test:model MODEL=<name>` | Run tests for a single model |
| `task coverage` | Run tests and print coverage summary |
| `task coverage:report` | Run tests and generate `coverage/lcov.info` for Coveralls |
| `task coverage:upload` | Upload `coverage/lcov.info` to Coveralls (local token required) |
| `task preview MODEL=<name>` | Live browser preview via `ocp_viewer` (default: `example_bracket`) |
| `task preview:yacv MODEL=<name>` | Browser preview via `yacv-server` |
| `task export` | Export STEP, STL, and 3MF for all discovered models to `dist/` |
| `task export -- <name>` | Export a specific model |
| `task release MODEL=<name> [BUMP=<ver>]` | Bump `model.json`, verify, tag `<name>/v<ver>`, and push release |
| `task release:summary MODEL=<name> -- [range]` | Generate categorized per-model release notes (use `--dry-run` to preview) |
| `task docs:assets` | Export models and generate SVG projections, downloads, and GLB viewers |
| `task docs:build` | Prepare docs assets and build static Zensical site in `site/` |
| `task docs:serve` | Prepare docs assets and serve Zensical site at `http://0.0.0.0:8000` |
| `task llms` | Regenerate `llms-full.txt` from `llms.txt` and Markdown docs |
| `task check` | Run full local verification (`lint` + `test` + `export`) |
| `task clean` | Remove `dist/`, `site/`, generated docs assets, coverage artifacts, and local caches |

## :shield: Continuous Integration

- **CI (`.github/workflows/ci.yml`):** Runs `ruff` lint/format checks, `pytest` with LCOV coverage upload to Coveralls, STEP/3MF/STL exports, and uploads `cad-exports` artifacts on every PR and push to `main`.
- **Docs (`.github/workflows/docs.yml`):** Exports CAD models, builds projection SVGs and interactive `<model-viewer>` HTML pages, builds the Zensical site, and deploys to GitHub Pages via separate `build` and `deploy` jobs.
- **Release (`.github/workflows/release.yml`):** Triggered by `<model>/v<semver>` tags (or `workflow_dispatch`), validates `model.json`, runs Ruff and targeted `pytest`, exports STEP/3MF/STL and projection SVGs, packages zip bundle + `SHA256SUMS`, generates notes via `scripts/release_summary.py`, and publishes with `--latest=false`.

## :robot: AI Agent Context

- [`llms.txt`](https://raw.githubusercontent.com/nicholaswilde/build123d-models/main/llms.txt) — curated repository index for AI agents
- [`llms-full.txt`](https://raw.githubusercontent.com/nicholaswilde/build123d-models/main/llms-full.txt) — generated single-file bundle of `llms.txt` and project docs (`task llms`)
- [`AGENTS.md`](https://raw.githubusercontent.com/nicholaswilde/build123d-models/main/AGENTS.md) — repository rules, tooling standards, and modeling workflow

## :handshake: Contributing

1. Add or update models under `models/<model_name>/` following the `model.py` + `test_model.py` pattern.
2. Keep all dimensions in millimeters with FDM/SLA DFM tolerances and manifold tests passing.
3. Run `task check` before opening a pull request; never commit `dist/`, `site/`, `.venv/`, or raw `.step`/`.stl`/`.3mf` files.
