# General Notes — Project Structure

Structural map of the workspace. This file describes WHAT things are and WHERE they live. Behavioral/pitfall notes live in `ai-notes.md`; forward-looking work lives in `plan/`.

## Workspace Layout

```
C:\evil_vs_neuro_64\
├── sm64\               # Gumbo64/sm64-AI — CHOSEN Phase 0 base (sm64ex-coop + Python AI env); private engine, pinned, patched; WSL2 clone at ~/sm64
├── evil-vs-neuro-64\   # OUR project repo (this repo) — plan/, notes, bridge/schema/recorder/context modules, patches/, build scripts
├── decomp-archive\     # old N64 decomp fork (n64decomp/sm64) — reference only, redundant with engine
├── neuro-sdk\          # Neuro-sama game API + official SDKs (reference only)
├── ROM\                # user-supplied SM64 (USA).z64 — used ONCE for asset extraction, then only cached assets are needed
├── ai-notes.md         # pitfalls & reminders for agents
├── general-notes.md    # this file — structural notes
└── plan\               # forward-looking .md plans (see plan/README.md)
```

## Repo: decomp-archive (N64 decomp, reference only)

Base: official `n64decomp/sm64` decompilation. Now renamed `decomp-archive` (2026-08-12) because the **engine (`sm64/` = Gumbo64/sm64-AI) contains the same behavior C source** — this repo is only a reference for behavior/source reading, and the project name now belongs to our own repo above. We do not do match-decomp or ROM builds.

### Top-level layout (from README)

| Path | Purpose |
|------|---------|
| `actors/` | per-enemy subfolders with behavior, geo, and display lists (e.g. `goomba/`, `koopa/`, `boo/`, `bobomb/`) |
| `asm/` | hand-written MIPS assembly + `non_matchings/` for uncompiled functions |
| `assets/` | animation + demo data |
| `bin/` | display list/texture ordering C files |
| `build/` | build output (created by make) |
| `data/` | behavior scripts, misc data |
| `enhancements/` | example source patches (fps.patch, debug_box.patch, record_demo.patch) |
| `include/` | headers |
| `levels/` | level scripts, geo, display lists |
| `lib/` | SDK library code |
| `rsp/` | RSP microcode (audio + Fast3D) |
| `sound/` | sequences/samples/banks |
| `src/` | game C source |
| `text/` | dialog, level names |
| `tools/` | build tooling |
| `sm64.us.sha1` etc. | expected ROM hashes per region |
| `Makefile` | build entry point |

### `src/` detail (the part we'll touch)

| Path | Relevance |
|------|-----------|
| `src/game/behaviors/` | all enemy behavior script definitions (the "moves" catalog for V1) |
| `src/game/behavior_actions.c` | behavior action implementations |
| `src/game/mario_actions_*.c` | Mario's action state machines (the "control player" layer for V2) |
| `src/game/mario.c/.h` | `gPlayer1Controller`, Mario struct, input glue |
| `src/game/hud.c`, `ingame_menu.c` | HUD, coin/star counters (coin economy hooks for V1) |
| `src/game/interaction.c` | interactions between Mario and objects (damage events) |
| `src/game/object_helpers.c`, `spawn_object.c` | object spawn infrastructure (spawning enemies/hurdles) |
| `src/game/main.c`, `game_init.c` | loop and init (where a bridge/tick hook could go) |
| `src/game/print.c` | debug text printing (useful for debugging state) |
| `src/engine/` | script processing engines, math utils |

### Behavior scripts — the "enemy moves" source of truth (V1)

Enemy capabilities are expressed as behavior scripts and their action functions, e.g.:

| Enemy | Actor dir | Notable behaviors (moves) |
|-------|-----------|---------------------------|
| Goomba | `actors/goomba/` | walk, hop, squish-death |
| Koopa | `actors/koopa/` | walk, retract into shell, shell slide/kick |
| Bob-omb | `actors/bobomb/` | walk, self-destruct |
| Boo | `actors/boo/` | hover/fly, chase, turn transparent when looked at |
| Bullet Bill | `actors/bullet_bill/` | fly straight, explode |
| Chain Chomp | `actors/chain_chomp/` | lunge/jump on chain |
| Thwomp | `actors/thwomp/` | rise/fall crush |
| Whomp | `actors/whomp/` | slam, fall over |
| Piranha Plant | `actors/piranha_plant/` | bite, emerge, sometimes fire |
| Pokey | `actors/pokey/` | walk, throw head |
| Fly Guy | `actors/flyguy/` | fly, propeller attack |
| Lakitu | `actors/lakitu_enemy/` | fly, throw Spinies |
| Spiny | `actors/spiny/` | walk, hurt-on-contact |
| Monty Mole | `actors/monty_mole/` | burrow, throw dirt |
| Snufit | `actors/snufit/` | float, shoot |
| Mr I | `actors/mr_i_eyeball/` | hover, laser |
| Chuckya | `actors/chuckya/` | grab + throw |
| Swoop | `actors/swoop/` | fly, dive |
| Klepto | `actors/klepto/` | fly, steal cap |
| Bully | `actors/bully/` | charge, push |
| Eyerok | `actors/eyerok/` | hands rise, punch |
| Wiggler | `actors/wiggler_*/` | crawl, charge when angry |
| King Bob-omb | `actors/king_bobomb/` | throw bombs, ground pound jump |
| Bowser | `actors/bowser/` | fire breath, jump, tail swing |

A definitive catalog will be built as `plan`/V1 work — this table is the starting sketch.

## Repo 2: neuro-sdk (reference only)

| Path | Purpose |
|------|---------|
| `API/` | the authoritative API: `SPECIFICATION.md` (message formats), `README.md`, `PROPOSALS.md` (future features) |
| `Godot/` | official Godot SDK + example project |
| `Unity/` | official Unity SDK |
| `Web Game Runner/` | web-based runner |
| `Randy/` | test bot that mimics Neuro (random actions) — use this to test before real Neuro |
| `CHANGELOG.md` | API/SDK change log |

### Neuro API at a glance (full detail in `API/SPECIFICATION.md`)

Protocol: WebSocket, plaintext JSON messages, two directions:
- **Game → Neuro:** `startup`, `context`, `actions/register`, `actions/unregister`, `actions/force`, `action/result`.
- **Neuro → Game:** `startup` (ack, contains `characterId` = `neuro`|`evil`), `action` (contains `id`, `name`, JSON-stringified `data`).

Core concept: the game describes state as **text**; Neuro replies by **choosing a registered action**. Every action has a name + description + JSON schema; the game must respond with `action/result` quickly.

## Roles (the two playable systems)

- The game is **evil-vs-neuro**: two playable systems, **Neuro** and **Evil**.
- They occupy the **protagonist** and **antagonist** roles (assignment = config flag per session; the twins are symmetric in capability).
- **Coin economies are per-role and separate** — protagonist coins and antagonist coins are two distinct pools, never merged into one counter. Each system owns one `MarioState`/player slot, so `numCoins` is per-system by construction (see `plan/09` "Roles & coin separation").
- In V1 (plan 01), Neuro plays the antagonist (Master of Enemies) against a human/protagonist Mario; the full dual-system layout is V3 (plan 03).

## Key Architectural Tension (why our plan files matter)

- SM64 runs at 60fps on N64/emulator and is a real-time platformer.
- Neuro is turn-based (text in, text out, can only make "low APM" decisions well).
- Therefore the integration must be a **bridge**: Neuro = brain (high-level choices), a **local controller** = hands (exact button/movement execution). Every plan in `plan/` builds on this assumption.
- **Decided (`plan/00-foundation.md` + `plan/08`/`plan/09`, 2026-08-12):** run the game on the **PC port `Gumbo64/sm64-AI`** (sm64ex-coop + Python AI env) built in WSL2 — not an emulator, not our own bridge into sm64ex. It compiles to a shared object loaded in-process via ctypes, driven synchronously (`step_pixels(input, N)` = one decision → N deterministic frames). Our new work = canonical state schema, V1 systems, recorder, telemetry, context generator, KPI grader.
