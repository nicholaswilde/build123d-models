#!/usr/bin/env bash
set -euo pipefail

REPO_NAME="${1:-build123d-models}"

gh repo create "nicholaswilde/${REPO_NAME}" \
  --private \
  --source=. \
  --remote=origin \
  --disable-wiki

gh repo edit "nicholaswilde/${REPO_NAME}" \
  --delete-branch-on-merge

uv sync --all-groups
task check
