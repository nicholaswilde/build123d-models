---
name: new-model
description: "Scaffold and TDD-verify a new parametric build123d 3D CAD model under models/<name>/ with DFM tolerances and manifold tests. Trigger: /new-model, \"new model\", \"create cad model\", \"add build123d model\"."
---

# New Model

Scaffold and verify parametric `build123d` CAD model.

## Steps

1. Create package files under `models/<model_name>/`:
   - `__init__.py` (empty)
   - `model.json`: manifest with `name` (matching dir), `version` (starting at `"0.1.0"`), and `description`.
   - `model.py`: expose `build(...) -> Part | Compound` with typed mm params.
   - `test_model.py`: import assertions from `tests/helpers.py`:
     - `assert_valid_solid(model)`
     - `assert_bounding_box(model, x=..., y=..., z=...)`
     - `assert_print_ready_mesh(model)`
     - `assert_no_interference(part_a, part_b)` for multi-part assemblies

2. Follow 3D printing DFM rules:
   - Units in millimeters (mm)
   - Min wall: >= 1.2 mm (FDM), >= 1.0 mm (SLA/MJF) unless specified
   - Radial clearance: 0.2–0.3 mm mating fits; standard fastener holes
   - Prefer `bd_warehouse` for printable threads and standard hardware

3. Verify lint, tests, and STEP/3MF/STL export:

   ```bash
   rtk task check
   ```

4. Update `README.md`, `docs/index.md`, add `docs/models/<model_name>.md` + `zensical.toml` nav entry, and update `llms.txt`.

5. Commit with Conventional Commits (`feat: add <model_name> model`); include
   `Fixes #<number>` when closing a GitHub issue.
