---
name: release
description: Cuts independent per-model releases in build123d-models using models/<model>/model.json and <model>/v<semver> tags via scripts/release.sh. Trigger: /release, "release model", "cut release", "tag release".
---

# /release [model] [patch|minor|major|<version>]

Cuts a versioned GitHub Release for a single CAD model using `models/<model>/model.json` and `<model>/v<semver>` tags.

## Protocol

1. **Resolve Model**: Use explicit `<model>` arg, else read `MODEL=` from environment / root `.env` (never print unrelated keys or commit `.env`).

2. **Dry-Run First (optional / when confirming)**:

   ```bash
   rtk task release MODEL=<model> [BUMP=<patch|minor|major|ver>] -- --dry-run
   # or
   ./scripts/release.sh --dry-run <model> [patch|minor|major|<ver>]
   ```

3. **Cut Release**: Runs `task lint`, `uv run pytest -v models/<model>/ tests/`, and `task export -- <model>`, bumps `models/<model>/model.json`, validates JSON, commits `chore(release): bump <model> to v<version>` if changed, tags `<model>/v<version>`, and pushes atomically to `origin main`:

   ```bash
   rtk task release MODEL=<model> [BUMP=<patch|minor|major|ver>]
   # or
   ./scripts/release.sh <model> [patch|minor|major|<ver>]
   ```

   - Initial release with no `<model>/v*` tag uses `model.json` version (e.g. `0.1.0`) when `BUMP` is omitted.
   - Subsequent releases with no `BUMP` default to `patch`.
   - Releases must run from a clean `main` branch.

4. **Monitor Release Workflow**: Triggered on `*/v[0-9]+.[0-9]+.[0-9]+` and prerelease tags:

   ```bash
   rtk gh run list --workflow=release.yml --limit 5 | cat
   rtk gh release view <model>/v<version> | cat
   ```

   Releases publish with `--latest=false` so one model never hijacks the repo-wide Latest badge.
   Attached assets include STEP, 3MF, STL, `iso.svg`, `top.svg`, `front.svg` projections, combined bundle zip, `LICENSE`, `README.md`, and `SHA256SUMS`.
