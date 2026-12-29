# :triangular_ruler: build123d Models :printer:

[![ci](https://img.shields.io/github/actions/workflow/status/nicholaswilde/build123d-models/ci.yml?label=ci&style=for-the-badge&branch=main&logo=github-actions)](https://github.com/nicholaswilde/build123d-models/actions/workflows/ci.yml)
[![task](https://img.shields.io/badge/Task-Enabled-brightgreen?style=for-the-badge&logo=task&logoColor=white)](https://taskfile.dev/#/)
[![license](https://img.shields.io/badge/License-Apache%202.0-blue?style=for-the-badge)](LICENSE)

Code-first, TDD-driven parametric 3D CAD solid models built with [build123d](https://github.com/gumyr/build123d) (Python + OpenCASCADE), tested with `pytest` and `trimesh`, and exported for 3D printing prototype services.

> **3D Printing Prototype Service Submission:** Always submit **STEP (`.step`)** files (`dist/<model_name>/<model_name>.step`) to prototype services (e.g., JLCPCB, PCBWay, Craftcloud, Xometry, Protolabs) to preserve exact B-Rep geometry and millimeter units without mesh faceting. STL and 3MF exports are also generated for local slicers and mesh-based DFM checks.

---

## :rocket:&nbsp; TL;DR

### :gear:&nbsp; Quick Start

```bash
task setup
task preview
task check
```

### :package:&nbsp; Models

| Model             | Dimensions         | Source                                                   |
| :---------------- | :----------------- | :------------------------------------------------------- |
| `example_bracket` | 60mm × 30mm × 6mm  | [`models/example_bracket/`](models/example_bracket/)     |

---

## :computer:&nbsp; Local Browser Preview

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

---

## :balance_scale: License

[Apache License 2.0](LICENSE)

---

## :writing_hand: Author

This project was started in 2026 by [Nicholas Wilde][2].

[2]: <https://github.com/nicholaswilde/>
