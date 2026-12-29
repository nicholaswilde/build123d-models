# :triangular_ruler: build123d Models :printer:

[![ci](https://img.shields.io/github/actions/workflow/status/nicholaswilde/build123d-models/ci.yml?label=ci&style=for-the-badge&branch=main&logo=github-actions)](https://github.com/nicholaswilde/build123d-models/actions/workflows/ci.yml)
[![docs](https://img.shields.io/badge/docs-zensical-blue?style=for-the-badge)](https://nicholaswilde.io/build123d-models)
[![Coveralls](https://img.shields.io/coveralls/github/nicholaswilde/build123d-models/main?style=for-the-badge&logo=coveralls)](https://coveralls.io/github/nicholaswilde/build123d-models?branch=main)
[![task](https://img.shields.io/badge/Task-Enabled-brightgreen?style=for-the-badge&logo=task&logoColor=white)](https://taskfile.dev/#/)
[![license](https://img.shields.io/badge/License-Apache%202.0-blue?style=for-the-badge)](LICENSE)

Code-first, TDD-driven parametric 3D CAD solid models built with [build123d](https://github.com/gumyr/build123d) (Python + OpenCASCADE), tested with `pytest` and `trimesh`, and exported as STEP, 3MF, and STL for 3D printing prototype services.

---

## :rocket:&nbsp; TL;DR

### :gear:&nbsp; Quick Start

```bash
task setup
task preview
task check
task docs:serve
```

### :package:&nbsp; Models

| Model | Dimensions | Docs | Source |
| :--- | :--- | :--- | :--- |
| `example_bracket` | 60mm × 30mm × 6mm | [View model](https://nicholaswilde.io/build123d-models/models/example_bracket/) | [`models/example_bracket/`](models/example_bracket/) |
| `zigbee_garland_enclosure` | 60.5mm × 51.2mm × 43.2mm | [View model](https://nicholaswilde.io/build123d-models/models/zigbee_garland_enclosure/) | [`models/zigbee_garland_enclosure/`](models/zigbee_garland_enclosure/) |

---

## :book:&nbsp; Documentation

Interactive 3D previews, isometric/top/front SVG projections, downloadable STEP/3MF/STL exports, TDD workflow, and full task reference are hosted on the [build123d-models documentation site](https://nicholaswilde.io/build123d-models). See [`llms.txt`](llms.txt) for AI agent indexing.

---

## :handshake: Contributing

See [Contributing](https://nicholaswilde.io/build123d-models/workflow/#contributing).

---

## :balance_scale: License

​[Apache License 2.0](LICENSE)

---

## :writing_hand: Author

​This project was started in 2026 by [Nicholas Wilde][2].

[2]: <https://github.com/nicholaswilde/>
