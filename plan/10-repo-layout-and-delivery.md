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

- [ ] Repo hosting: **DECIDED — public GitHub** (`DeviousSiddy/evil-vs-neuro-64`), pushed 2026-08-12. Decomp fork renamed to `sm64-decomp` to free the name.
- [ ] License for our code: still placeholder — pick one (MIT/BSD/Apache) before real release.
- [x] `decomp-archive`: kept as reference (non-destructive default); its public home is now `DeviousSiddy/sm64-decomp`. Safe to delete locally later — the engine contains the same behavior C source.

## Next steps after this plan — DONE 2026-08-12

1. ~~Renames~~ `sm64-AI`→`sm64` (Win+WSL), `evil-vs-neuro-64`(decomp)→`decomp-archive`, WSL venv recreated at `~/sm64/.venv` (old venv's pip shebang survived folder moves — delete + recreate, don't overlay).
2. ~~Create project repo~~ `C:\evil_vs_neuro_64\evil-vs-neuro-64` (`git init -b main`, root commit `35ee087`); `plan/` + notes + `dev/` moved in.
3. ~~Capture patches~~ `patches/01-game-state-struct.patch` (3 files) + `engine-commit.txt` = `fa88c37234af93372d454e7b2b28045931a727a2`.
4. ~~Scaffolding~~ `.gitignore`, `.gitattributes` (LF for *.patch/*.sh/*.py), `README.md`, `LICENSE` (placeholder — license TBD), `scripts/build.sh` (verified: detects applied patches, builds clean).
5. ~~Path references~~ docs updated `sm64-AI` → `sm64`.
6. ~~Initial commit~~ done.
7. Resume Phase 0 spike work inside the repo's module dirs (recorder next, per plan 07).

## Repo hygiene (rules)

- Engine (`sm64/`): working tree stays dirty by design (patches applied); **never `git add`/commit/push** in it.
- After editing engine files, regenerate the patch: `cd ~/sm64 && git diff -- <files> > /mnt/c/evil_vs_neuro_64/evil-vs-neuro-64/patches/<name>.patch`.
- New patches must also be mirrored in the repo's `patches/` before committing.
- ROM/engine/SDK/decomp-archive never enter this repo.

## Git workflow (lightweight, trunk-based — NOT GitFlow)

- **`main` is always-shippable.** Solo pace → commit directly to `main` in small atomic commits (plan docs in one commit, code+its patch in another).
- **Topic branches** only for parallel/risky work (e.g. bridge + recorder at once, big refactors). Short-lived, merged straight back to `main`. No develop/release/hotfix ceremony.
- **Commit style:** short summary line + body (see existing history: `plan/10: …`, `add recorder spike`).
- **Milestone tags** at Phase 0 checkpoints (e.g. `phase0-spike0`, `phase0-recorder`).
- **Engine edit rule:** engine is never committed — every engine change ships as a patch file in this repo.
- **"Just in case" = backup, not branches.** The recovery story is: repo lives in ≥2 places (remote below), and the engine is reproducible via `scripts/build.sh` (re-clone → apply patches → build). Everything we lose can be rebuilt from this repo + the pinned `engine-commit.txt`.
- **Remote — DECIDED 2026-08-12: public GitHub** (`DeviousSiddy/evil-vs-neuro-64`, branch `main`). The public decomp fork was renamed `evil-vs-neuro-64` → `sm64-decomp` (GitHub auto-redirects old links) to free the name; local `decomp-archive` remote updated to match. Push via `git push` after commits.
- **Public-repo exposure (read before pushing scrubbed content):** the repo is world-readable. Currently it contains rig/TheBarracks details (HW specs, `192.168.100.60`, LAN notes), local paths (`C:\evil_vs_neuro_64`, `~/sm64`), and the ROM filename. Nothing illegal, but scrub before public push if those details bother you.
- **License: still TBD** — public repo with a placeholder LICENSE defaults to all-rights-reserved. Pick a real license for our code (MIT/BSD/Apache) when ready.
