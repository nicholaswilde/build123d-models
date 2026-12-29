---
name: export-model
description: "Export print-ready STEP (primary for 3D printing prototype services), high-res STL, and 3MF files via scripts/export.py. Trigger: /export-model, \"export model\", \"export step\", \"generate stl\", \"export 3mf\"."
---

# Export Model

Export CAD artifacts via `scripts/export.py`.

## Commands

- Export all discovered models under `models/`:

  ```bash
  rtk task export
  ```

- Export specific model(s):

  ```bash
  rtk task export -- <model_name>
  ```

## Outputs

Writes to `dist/<model_name>/` (gitignored; never commit):

- `<model_name>.step` — primary submission format for 3D print prototype
  services (exact B-Rep, mm units)
- `<model_name>.stl` — high-res mesh (`tolerance=0.01`, `angular_tolerance=0.1`)
- `<model_name>.3mf` — mesh package via `Mesher`

Run `rtk task check` to verify lint, tests, and export together.
