# Plan 10 — Repo Layout & Delivery Preparation

**Status: DECIDED 2026-08-12 — separate the base engine from our project; our project becomes its own git repo. In execution.**

## Decision

`C:\evil_vs_neuro_64` is a **workspace**, not a repo. It currently holds three git repos (`evil-vs-neuro-64` = N64 decomp fork, `sm64-AI` = Gumbo64/sm64-AI engine clone, `neuro-sdk`) plus **unversioned** `plan/`, notes, `ROM/`, `tmp/`.

We separate by role so that:
1. **Our own new code is cleanly ours** (license decision: internal tooling; publish only our own code). Anything we write inside the engine is entangled with GPL-2.0 co-op + "all rights reserved" upstream changes and cannot ship. Our code moves to our own repo as **patches + modules**.
2. **The ROM never shares a git root with anything** (one `git add .` mistake = copyrighted asset in history forever).
3. **Our IP (`plan/`, notes) gets version control** — it currently has none.

## Target layout

```
C:\evil_vs_neuro_64\
├── sm64\                  # base ENGINE (was sm64-AI; Gumbo64 clone, branch coop, pinned commit in engine-commit.txt)
│                          #   our fork edits stay as applied working-tree patches, NEVER pushed to origin
├── evil-vs-neuro-64\      # NEW project repo (ours, publishable): plan/, notes, patches/, bridge/, schema/,
│                          #   recorder/, context/, build scripts, README, LICENSE, .gitignore
├── decomp-archive\        # old N64 decomp fork (was evil-vs-neuro-64) — reference only
├── neuro-sdk\             # reference only (never modified)
├── ROM\                   # private, excluded from every repo
└── tmp\                   # throwaway
```

WSL mirror: engine at `~/sm64` (was `~/sm64-AI`), venv at `~/sm64/.venv` (recreated after move).

## Engine patch workflow (our edits stay in our repo)

- Our C/Python edits to the engine (`src/pc/gfx/gfx_pc.h`, `src/pc/pc_main.c`, `env/sm64_env.py`, …) are captured as `.patch` files in the project repo: `patches/01-game-state-struct.patch`.
- The engine working tree keeps them applied for local dev; `git diff` regenerates the patches. `git status` stays dirty by design; never commit/push in the engine.
- `scripts/build.sh` = clone/pin engine → apply patches → `make` in WSL. Reproducible from a clean machine.
- Engine commit pinned in `engine-commit.txt` (record `git rev-parse HEAD` of the engine).

## What lives where

| Thing | Repo |
|---|---|
| plan/, ai-notes.md, general-notes.md | project repo (ours) |
| bridge, schema serializer, recorder, context generator, telemetry, KPI grader | project repo (ours) |
| V1 systems (modifier/possession/economy) — engine C code | engine, as patches |
| GAME_STATE_STRUCT + state extraction | engine, as patches |
| build automation | project repo |
| ROM | nowhere (private sibling dir) |
| engine clone (Gumbo64) | private sibling dir `sm64/`, pinned, unmodified upstream remote |
| neuro-sdk | private sibling dir, reference only |

## Open questions / assumed defaults (reversible)

- [ ] Repo hosting: **local git only for now** (no remote). Adding GitHub later (private→public) is trivial — nothing depends on it today. Default assumed.
- [ ] `decomp-archive`: **kept as reference** (non-destructive default). Safe to delete later — the engine contains the same behavior C source; we do not do match-decomp or ROM builds.

## Next steps after this plan

1. Renames: `sm64-AI`→`sm64` (Win+WSL), `evil-vs-neuro-64`(decomp)→`decomp-archive`, recreate WSL venv at `~/sm64/.venv`.
2. Create project repo `C:\evil_vs_neuro_64\evil-vs-neuro-64`; move `plan/` + notes in.
3. Capture `patches/01-game-state-struct.patch` + `engine-commit.txt` from the engine.
4. Add `.gitignore` (ROM/sm64/neuro-sdk/decomp-archive/tmp excluded), `README.md`, `LICENSE`, `scripts/build.sh`.
5. Update path references in docs (`sm64-AI` → `sm64`).
6. Initial commit in project repo.
7. Resume Phase 0 spike work inside the repo's module dirs.
