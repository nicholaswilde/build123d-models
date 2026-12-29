---
name: release-summary
description: Generates per-model GitHub release notes from git logs scoped to models/<model> and docs/models/<model>.md using scripts/release_summary.py. Trigger: /release-summary, "release summary", "generate release notes".
---

# /release-summary [model] [range]

Generates categorized Markdown release notes for a single CAD model and updates the existing GitHub release in-place.

## Protocol

1. **Resolve Model**: Pass `--model <name>`, let it infer from `<model>/vX.Y.Z` tag range, or rely on `MODEL` from environment / root `.env`.

2. **Preview or Update**:

   ```bash
   # Preview without updating GitHub
   rtk task release:summary MODEL=<model> -- --dry-run
   rtk uv run python scripts/release_summary.py --model <model> [range] --dry-run

   # Update existing GitHub release in-place
   rtk task release:summary MODEL=<model> -- [range]
   rtk uv run python scripts/release_summary.py --model <model> [range]
   ```

   - Range accepts `<model>/v0.1.0..v0.2.0`, `<model>/v0.1.0..<model>/v0.2.0`, `v0.1.0..v0.2.0` (auto-prefixed with `<model>/`), `<model>/v0.1.0 to <model>/v0.2.0`, or a single tag.
   - Omit range to auto-select the latest two `<model>/v*` tags (or single tag / `HEAD`).
   - Pass `--all-paths` to include commits outside `models/<model>` and `docs/models/<model>.md`.

3. **Special Thanks**: Pass `--thanks "<Name>"` (and optional `--for "<reason>"`) or a full message to emit `### 🙏 **Special Thanks**`.

4. **Release Flags**: Updates in-place via `gh release edit` without forcing `--draft`, `--prerelease`, or `--latest`; pass them explicitly when needed. Falls back to `gh release create --draft --latest=false` if the release does not exist yet.

5. **PR & Issue Refs**: Deduplicates `#N` and GitHub issue/PR URLs from subjects and bodies; merges inline on categorized bullets and places remaining refs under `**Related Issues & PRs**`.
