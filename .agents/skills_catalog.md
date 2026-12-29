# Agent Skills Catalog

Catalog of custom Antigravity agent skills available in `build123d-models`.

| Skill | Description | Task / Command |
|---|---|---|
| [`export-model`](skills/export-model/SKILL.md) | Export STEP (primary for print services), high-res STL, and 3MF artifacts via `scripts/export.py` | `task export` / `task export -- <model_name>` |
| [`new-model`](skills/new-model/SKILL.md) | Scaffold and TDD-verify a new parametric `build123d` model with DFM tolerances and manifold tests | `task check` |
| [`preview-model`](skills/preview-model/SKILL.md) | Launch live local browser CAD preview via `ocp_viewer` or `yacv-server` | `task preview MODEL=<name>` / `task preview:yacv MODEL=<name>` |
