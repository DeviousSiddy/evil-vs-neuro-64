#!/usr/bin/env bash
# Record an intent-tagged gameplay segment (plan 07 Deliverable 4).
# Usage: ./scripts/record.sh --intent "jump_on(goomba_1)" --frames 120 --success 1
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENGINE_DIR="${SM64_ENV_DIR:-$HOME/sm64/env}"
VENV_PY="${SM64_PYTHON:-$HOME/sm64/.venv/bin/python}"

export LD_LIBRARY_PATH="${ENGINE_DIR}/build/us_pc${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec xvfb-run -a -s "-screen 0 640x480x24" "$VENV_PY" "$REPO_ROOT/scripts/record_segment.py" "$@"
