#!/usr/bin/env bash
# Upload local results to gs://niva-geodata/MarintNaturKart/results/ with the repository
# and commit that made them as object metadata. Usage in README.md (Repository Structure).
set -euo pipefail

DEST="${UPLOAD_DEST:-gs://niva-geodata/MarintNaturKart/results}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ $# -eq 0 ]; then
    echo "Usage: pixi run upload-results <file>..." >&2
    exit 1
fi

COMMIT=$(git -C "$REPO" rev-parse HEAD)
DIRTY=false
if [ -n "$(git -C "$REPO" status --porcelain --untracked-files=no)" ]; then
    DIRTY=true
    echo "Warning: uncommitted changes; source_commit=$COMMIT does not describe them." >&2
fi
if [ -z "$(git -C "$REPO" branch --remotes --contains "$COMMIT")" ]; then
    echo "Warning: $COMMIT is not pushed; source_commit points to code nobody else can see." >&2
fi
ORIGIN=$(git -C "$REPO" remote get-url origin | sed -E 's#^git@([^:]+):#https://\1/#; s#\.git$##')

META="source_repo=$ORIGIN,source_commit=$COMMIT,source_dirty=$DIRTY"
META+=",uploaded_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ),uploaded_by=$(whoami)@$(hostname)"

gcloud storage cp --custom-metadata="$META" "$@" "$DEST/"
