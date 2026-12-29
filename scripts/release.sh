#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
POSITIONAL=()

for arg in "$@"; do
  case "$arg" in
    --dry-run)
      DRY_RUN=1
      ;;
    -h|--help)
      cat << 'USAGE'
Usage: ./scripts/release.sh [--dry-run] <model> [patch|minor|major|<version>]

If <model> is omitted or the first argument is a bump action (patch|minor|major|<version>),
MODEL from the environment (or root .env) is used.
USAGE
      exit 0
      ;;
    *)
      POSITIONAL+=("$arg")
      ;;
  esac
done

is_action() {
  case "$1" in
    patch|minor|major|v[0-9]*|[0-9]*)
      return 0
      ;;
    *)
      return 1
      ;;
  esac
}

read_env_model() {
  if [ -n "${MODEL:-}" ]; then
    printf '%s\n' "$MODEL"
    return 0
  fi
  if [ -f ".env" ]; then
    local val
    val="$(grep -E '^MODEL=' .env | head -n 1 | cut -d= -f2- || true)"
    val="${val#\"}"
    val="${val%\"}"
    val="${val#\'}"
    val="${val%\'}"
    printf '%s\n' "$val"
  fi
}

DEFAULT_MODEL="$(read_env_model || true)"
MODEL_ARG=""
ACTION=""

if [ "${#POSITIONAL[@]}" -eq 0 ]; then
  MODEL_ARG="$DEFAULT_MODEL"
elif [ "${#POSITIONAL[@]}" -eq 1 ]; then
  if [ -d "models/${POSITIONAL[0]}" ]; then
    MODEL_ARG="${POSITIONAL[0]}"
  elif is_action "${POSITIONAL[0]}" && [ -n "$DEFAULT_MODEL" ]; then
    MODEL_ARG="$DEFAULT_MODEL"
    ACTION="${POSITIONAL[0]}"
  else
    MODEL_ARG="${POSITIONAL[0]}"
  fi
else
  MODEL_ARG="${POSITIONAL[0]}"
  ACTION="${POSITIONAL[1]}"
  if [ "${#POSITIONAL[@]}" -gt 2 ]; then
    echo "Error: Too many positional arguments." >&2
    exit 1
  fi
fi

if [ -z "$MODEL_ARG" ]; then
  echo "Error: No model specified and MODEL is not set." >&2
  exit 1
fi

TARGET_MODEL="$MODEL_ARG"
MODEL_DIR="models/${TARGET_MODEL}"
MODEL_FILE="${MODEL_DIR}/model.py"
MODEL_JSON="${MODEL_DIR}/model.json"

if [ ! -f "$MODEL_FILE" ]; then
  echo "Error: Model entrypoint not found: ${MODEL_FILE}" >&2
  exit 1
fi

if [ ! -f "$MODEL_JSON" ]; then
  echo "Error: Model manifest not found: ${MODEL_JSON}" >&2
  exit 1
fi

MANIFEST_NAME="$(uv run python -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["name"])' "$MODEL_JSON")"
if [ "$MANIFEST_NAME" != "$TARGET_MODEL" ]; then
  echo "Error: ${MODEL_JSON} name (${MANIFEST_NAME}) does not match model directory (${TARGET_MODEL})." >&2
  exit 1
fi

CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if [ "$CURRENT_BRANCH" != "main" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "Warning: Current branch is '${CURRENT_BRANCH}' (real release requires 'main')." >&2
  else
    echo "Error: Releases must be cut from 'main' (current branch: '${CURRENT_BRANCH}')." >&2
    exit 1
  fi
fi

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "Warning: Working tree has uncommitted changes to tracked files." >&2
  else
    echo "Error: Working tree has uncommitted changes to tracked files." >&2
    exit 1
  fi
fi

if [ "$DRY_RUN" -eq 0 ]; then
  echo "Fetching latest tags and commits from origin..."
  git fetch --tags origin
  git pull --rebase origin main
fi

CURRENT_VER="$(uv run python -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' "$MODEL_JSON")"
LATEST_TAG="$(git tag -l "${TARGET_MODEL}/v*" --sort=-v:refname | head -n 1 || true)"

if [ -n "$LATEST_TAG" ]; then
  BASE_VER="${LATEST_TAG#"${TARGET_MODEL}/v"}"
else
  BASE_VER="$CURRENT_VER"
fi

BASE_CORE="${BASE_VER%%-*}"
IFS='.' read -ra VER_PARTS <<< "$BASE_CORE"
MAJOR="${VER_PARTS[0]:-0}"
MINOR="${VER_PARTS[1]:-0}"
PATCH="${VER_PARTS[2]:-0}"

if [ -z "$ACTION" ]; then
  if [ -z "$LATEST_TAG" ]; then
    NEW_VER="$CURRENT_VER"
  else
    NEW_VER="${MAJOR}.${MINOR}.$((PATCH + 1))"
  fi
else
  case "$ACTION" in
    major)
      NEW_VER="$((MAJOR + 1)).0.0"
      ;;
    minor)
      NEW_VER="${MAJOR}.$((MINOR + 1)).0"
      ;;
    patch)
      NEW_VER="${MAJOR}.${MINOR}.$((PATCH + 1))"
      ;;
    v*)
      NEW_VER="${ACTION#v}"
      ;;
    [0-9]*)
      NEW_VER="$ACTION"
      ;;
    *)
      echo "Error: Unknown release action '${ACTION}'. Use: patch, minor, major, or explicit semver (e.g. 0.2.0)." >&2
      exit 1
      ;;
  esac
fi

if [[ ! "$NEW_VER" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$ ]]; then
  echo "Error: Invalid semver version '${NEW_VER}'." >&2
  exit 1
fi

NEW_TAG="${TARGET_MODEL}/v${NEW_VER}"

if git rev-parse "$NEW_TAG" >/dev/null 2>&1; then
  echo "Error: Git tag '${NEW_TAG}' already exists." >&2
  exit 1
fi

echo "Model:           ${TARGET_MODEL}"
echo "Current version: ${CURRENT_VER} (latest tag: ${LATEST_TAG:-none})"
echo "Target version:  ${NEW_VER}"
echo "Target tag:      ${NEW_TAG}"

if [ "$DRY_RUN" -eq 1 ]; then
  echo ""
  echo "[dry-run] Would run:"
  echo "  task lint"
  echo "  uv run pytest -v \"models/${TARGET_MODEL}/\" tests/"
  echo "  task export -- \"${TARGET_MODEL}\""
  echo "  Update ${MODEL_JSON} version: ${CURRENT_VER} -> ${NEW_VER}"
  if [ "$CURRENT_VER" != "$NEW_VER" ]; then
    echo "  git add ${MODEL_JSON}"
    echo "  git commit -m \"chore(release): bump ${TARGET_MODEL} to v${NEW_VER}\""
  fi
  echo "  git tag -a \"${NEW_TAG}\" -m \"Release ${TARGET_MODEL} v${NEW_VER}\""
  echo "  git push --atomic origin main \"${NEW_TAG}\""
  exit 0
fi

echo "Running pre-release verification for ${TARGET_MODEL}..."
task lint
uv run pytest -v "models/${TARGET_MODEL}/" tests/
task export -- "$TARGET_MODEL"

echo "Updating ${MODEL_JSON} to ${NEW_VER}..."
uv run python -c '
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = json.loads(path.read_text(encoding="utf-8"))
data["version"] = sys.argv[2]
path.write_text(f"{json.dumps(data, indent=2)}\n", encoding="utf-8")
' "$MODEL_JSON" "$NEW_VER"

uv run python -m json.tool "$MODEL_JSON" >/dev/null

if [ -n "$(git status --porcelain "$MODEL_JSON")" ]; then
  git add "$MODEL_JSON"
  git commit -m "chore(release): bump ${TARGET_MODEL} to v${NEW_VER}"
fi

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "Error: Working directory not clean after release bump." >&2
  exit 1
fi

echo "Tagging release ${NEW_TAG}..."
git tag -a "$NEW_TAG" -m "Release ${TARGET_MODEL} v${NEW_VER}"

echo "Pushing atomically to origin..."
git push --atomic origin main "$NEW_TAG"

echo "Release ${NEW_TAG} pushed successfully!"
