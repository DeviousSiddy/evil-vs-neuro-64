# evil-vs-neuro-64

Neuro vs Evil, playing Super Mario 64 — a turn-based bridge between the [Neuro-sama](https://github.com/vedal987/neuro-game-sdk) game API and a native SM64 PC port.

**This repo contains only OUR own code and planning docs.** The game engine and SDK are private sibling dependencies (see `plan/10-repo-layout-and-delivery.md`):

| Piece | Where | Role |
|---|---|---|
| This repo | — | plans, notes, our modules (bridge, schema, recorder, context), patches, build scripts |
| `sm64/` (sibling) | Gumbo64/sm64-AI, pinned commit in `engine-commit.txt` | base engine (sm64ex-coop + Python AI env); **private**, our edits live here only as applied patches |
| `ROM/` (sibling) | user-supplied `Super Mario 64 (USA).z64` | one-time asset extraction; **never committed, never shipped** |
| `neuro-sdk/` (sibling) | Neuro-sama API + SDKs | reference only |
| `decomp-archive/` (sibling) | n64decomp/sm64 | behavior-source reference; redundant with engine |

## Roles

The two playable systems are the **protagonist** and **antagonist** roles (Neuro/Evil, assignment configurable per session). **Coin economies are per-role and separate** — never merged. Details: `plan/09` "Roles & coin separation".

## Quick start (WSL2)

```bash
# 1. build the engine (see ~/sm64) once:
cd ~/sm64/env && make -j12 MAX_PLAYERS=20

# 2. apply OUR patches to the engine (after any fresh clone of it):
ENGINE=~/sm64 ./scripts/build.sh

# 3. run
cd ~/sm64/env && xvfb-run -a -s '-screen 0 640x480x24' python <script>
```

See `plan/09` for build/smoke/determinism details and `ai-notes.md` for pitfalls.

## Record intent-tagged gameplay (Phase 0, plan 07)

```bash
# scripted segment → ~/sm64/data/gameplay.db (SQLite)
cd ~/evil_vs_neuro_64/evil-vs-neuro-64   # this repo (WSL path /mnt/c/evil_vs_neuro_64/evil-vs-neuro-64)
bash scripts/record.sh --intent "jump_on(goomba_1)" --frames 120 --actions "0,1" --success 1 --notes "first pass"
```

Logs raw controller input + per-frame state + environment-condition fingerprint per segment. See `modules/recorder/` and `plan/07`.

```bash
# deterministic replay + verify of a recorded segment (bit-identical check)
bash scripts/replay.sh --segment <id>
```

Every session also writes JSON-lines logs (`~/sm64/data/logs/`), a telemetry event stream in the DB, a last-N-frames crash dump on failure (`~/sm64/data/crash/`), and can be viewed as text via `dev/debug_overlay.py --segment <id>`.

## Context for the twins (plan 07 D6)

```bash
# render decision context from a recorded segment: facts + per-cell history + recommendation
python scripts/context_demo.py --segment <id> --role hero    # hero or enemy
```

Rules-based facts (mario, threats, objective, actions, economy) + success history per condition cell; Ollama polish is the grounded upgrade path. See `modules/context/` and `plan/07`.

## License

Only the original code in this repo is ours. Engine = GPL-2.0 (sm64ex-coop) + "all rights reserved" upstream changes (Gumbo64/sm64-AI); ROM is Nintendo's. **This project does not redistribute the engine or the ROM.**
