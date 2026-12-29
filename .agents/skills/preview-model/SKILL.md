---
name: preview-model
description: "Launch live local browser CAD preview for a build123d model via ocp123d or yacv-server. Trigger: /preview-model, \"preview model\", \"launch cad viewer\", \"open ocp viewer\", \"preview yacv\"."
---

# Preview Model

Run local browser viewer via `scripts/preview.py`. `MODEL` defaults to `example_bracket`.

## Commands

- **`build123d-ocp-preview` (`ocp123d`)** *(default, hot reload at `http://127.0.0.1:3939/viewer`)*:

  ```bash
  rtk task preview MODEL=<model_name>
  # or explicitly:
  rtk task preview:ocp MODEL=<model_name>
  ```

- **`yacv-server`** *(GLTF/OCP viewer with measurements and clipping planes)*:

  ```bash
  rtk task preview:yacv MODEL=<model_name>
  ```

## Notes

- Model must expose `build()` in `models/<model_name>/model.py`.
- Supported `VIEWER` values: `ocp` (default) or `yacv`.
