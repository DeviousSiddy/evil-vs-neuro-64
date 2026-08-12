#!/usr/bin/env bash
# Apply our patches to the engine and build it.
# Usage: ENGINE=~/sm64 ./scripts/build.sh   (ENGINE defaults to $HOME/sm64)
set -euo pipefail

ENGINE="${ENGINE:-$HOME/sm64}"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PATCH_DIR="$REPO_DIR/patches"

echo "== engine: $ENGINE"
[ -d "$ENGINE/.git" ] || { echo "FATAL: $ENGINE is not a git clone. Clone Gumbo64/sm64-AI first (branch coop)."; exit 1; }

cd "$ENGINE"

pinned="$(cat "$REPO_DIR/engine-commit.txt")"
current="$(git rev-parse HEAD)"
if [ "$pinned" != "$current" ]; then
  echo "WARN: engine HEAD ($current) != pinned commit ($pinned). Consider resetting: git checkout $pinned"
fi

# ensure the ROM-derived assets are present (cached after first build)
if [ ! -d env/build ]; then
  echo "NOTE: engine not built yet. First build needs baserom.us.z64 in env/ (one-time; see plan/09)."
fi

for patch in "$PATCH_DIR"/*.patch; do
  [ -e "$patch" ] || continue
  if git apply --reverse --check "$patch" >/dev/null 2>&1; then
    echo "== already applied: $(basename "$patch")"
  else
    echo "== applying: $(basename "$patch")"
    git apply "$patch"
  fi
done

echo "== building (make -j12 MAX_PLAYERS=20)..."
cd env
make -j12 MAX_PLAYERS=20
echo "== done: $ENGINE/env/build/us_pc/sm64"
