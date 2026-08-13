#!/usr/bin/env bash
# Deterministic replay + verify of a recorded segment (plan 07 D5.3).
# Usage: ./scripts/replay.sh --segment <id>
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENGINE_DIR="${SM64_ENV_DIR:-$HOME/sm64/env}"
VENV_PY="${SM64_PYTHON:-$HOME/sm64/.venv/bin/python}"

export LD_LIBRARY_PATH="${ENGINE_DIR}/build/us_pc${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec xvfb-run -a -s "-screen 0 640x480x24" "$VENV_PY" "$REPO_ROOT/scripts/replay_segment.py" "$@"
