# Plan 09 — Assessment: Gumbo64/sm64-AI as the Phase 0 base

**Status: BUILT + SMOKE-TESTED + DETERMINISM-VERIFIED (WSL2 spike passed 2026-08-12). Verdict: adopt as the Phase 0 base. License decision: internal tooling; open-source only our own new code. ROM obtained by user (`C:\evil_vs_neuro_64\ROM`), sha1 verified, used once for asset extraction (cached in `.assets-local.txt`; ROM never needed again).**

## WSL2 build spike results (2026-08-12)

Environment: WSL2 Ubuntu 26.04, 12 vCPU / 31GB. Build: `make -j12 MAX_PLAYERS=20` → `build/us_pc/sm64` (ELF shared object, dlopen-able).

- **Build: PASS.** Needed `libgl1-mesa-dev` on top of `libsdl2-dev libglew-dev libasound2-dev libpng-dev`.
- **`HEADLESS=1` is broken in this fork** — the DUMMY backend leaves `gfx_opengl.c` without GL headers and compile-fails. Don't use it; run headless instead via `xvfb-run` + normal GL build. (audio falls back to `audio_null` on a machine with no sound device — harmless ALSA warnings.)
- **Bug fixed: `main_func` ABI mismatch.** C signature takes a 10th arg `char* configLanguage`; Python passed only 9 → garbage pointer → `SIGSEGV` in `djui_language_init`. Fixed `sm64_env.py` to pass `b"English"`.
- **Smoke test: PASS.** `SM64_ENV(MAX_PLAYERS=1, IMG_WIDTH=128, IMG_HEIGHT=128)` → `reset()` → `step()` returns per-agent `(128,128,3) uint8` pixel obs + numeric state (pos/vel/health/heightAboveGround/deathNotice) + reward. Use the **parallel PettingZoo API** (`step({agent: action})`, no `last()`).
- **Determinism: PASS (strong).** Two fresh processes, identical input action sequences from a clean `reset(random_moves=0)`: **bit-identical** pixel frames and physics (pos/vel/height/health) across the whole trajectory. The default `reset()` does 10 random warmup moves → causes variance only in a 6×6 cosmetic HUD glyph (camera-mode icon); physics is unaffected and identical across processes regardless.
- ROM-only-once confirmed empirically: extraction is cached; after first build the ROM is not read again.
- Asset-pipeline note (for later asset swapping): textures are `.png` (1706) + sound `.aiff` (223) + `.m64` (135) extracted into the tree; `.gitignore` whitelists `*custom*` assets; dynos/PNG-based texture loading makes Neuro/Evil asset replacement a supported path (see plan 08 Part 3).

Commands that work (WSL2):
```
cd ~/sm64/env && make -j12 MAX_PLAYERS=20
cd ~/sm64 && python3 -m venv .venv && . .venv/bin/activate && pip install pettingzoo gymnasium pillow numpy
cd env && xvfb-run -a -s '-screen 0 640x480x24' python <script>
```

## What the repo actually is

A fork of **sm64ex-coop** (which descends from sm64ex → sm64-port → n64decomp/sm64) with a Python AI interface. The key architectural fact:

> **The game compiles to a shared library (`sm64.dll` / `libsm64.so`) that Python loads in-process via ctypes and drives synchronously.**

No emulator. The engine is native C, the same decomp family as our `evil-vs-neuro-64`.

## Exported C API (from `env/src/pc/pc_main.c`)

| Function | Purpose |
|---|---|
| `main_func(gamedir, userpath, invisible, collision, seekMode, compass, imgW, imgH, topDown)` | Init game in-process as a DLL |
| `step_pixels(inputs[MAX_PLAYERS], n_steps)` | **Apply inputs for N physics frames, then render each player and return per-player state structs** |
| `reset()` | `dynos_warp_restart_level()` + reset health/lives |
| `set_compass_targets(targets)` | Set compass HUD targets (and hide&seek partner tracking) |
| `makemariolol()` | Spawn up to MAX_PLAYERS bot Marios in the same level |
| `max_players_reminder()` | Returns MAX_PLAYERS (compile-time) |

`update_controllers()` injects per-player stick + A/B/Z into the standard `gControllers` pipeline — so inputs go through the normal engine path, not a fake input layer.

## State exposed per player (`GAME_STATE_STRUCT`)

pixels (custom-res RGB image), health (`>>8`), deathNotice, pos XYZ, vel XYZ, heightAboveGround, partner pos/vel (other player's state — used by hide&seek).

## What this means for us (the big win)

1. **Turn-based sync already solved.** `step_pixels(input, FRAME_SKIP)` = one decision → N deterministic frames → new state. This is exactly the loop Neuro's turn-based API wants. We don't build the pause-slot bridge; we inherit it.
2. **Multi-instance solved.** Each env instance copies the DLL to `sm64_<id>.(dll|so)` and loads its own → isolated global state. N games per Python process.
3. **Headless solved.** Makefile: `HEADLESS=1`, `RENDER_API=DUMMY`, `WINDOW_API=DUMMY`, `AUDIO_API=DUMMY` exist. (**Note 2026-08-12:** `HEADLESS=1` is broken in this fork — use GL build + `xvfb-run` instead.)
4. **Determinism mostly solved.**
   - Game RNG (`gRandomSeed16`) is a **deterministic sequence, never time-seeded**.
   - **`gOverrideRngPosition`** (`rng_position.c`) already provides TAS-style RNG seed forcing — our "seeded RNG" requirement.
   - Logic loop is `game_loop_one_iteration()` + `smlua_update()`; network_update is commented out; frame pacing/interpolation/delay disabled (MAX_GAME_SPEED). No wall-clock in logic.
   - Remaining risks to verify empirically: Lua hooks using `os.time`, `srand(time(0))` in `pc/utils/misc.c` + `pc/mods/mods.c` (network session ids; likely inert with no clients), goddard intro.
5. **Lua API inherited (sm64ex-coop).** The provided mod (`env/mods/compass/main.lua`) already implements: level selection via `gLevelValues.entryLevel`, **death → teleport to start + heal + `deathNotice` flag** (an auto-recovery pattern — matches our recovery requirement), dialog eater. `warp_to_level(level, area, act)` exists for runtime level/area/act loading.
6. **RL examples + pretrained models** — CleanRL PPO (image, LSTM) with curiosity, hide&seek; existing training loop we can reuse for the Plan 05 AI-player track.

## Roles & coin separation (design fact, user-confirmed 2026-08-12)

- The **two playable systems** are the **protagonist** and the **antagonist** roles (Neuro = one, Evil = the other; assignment is a config flag per session).
- **Coin economies are per-role and separate** — protagonist coins and antagonist coins are two distinct pools, never merged into one global counter.
- Implementation consequence: each system owns its own `MarioState` (one player slot), so per-player `numCoins` already keeps the pools apart at the source; the schema/bridge must keep them under distinct keys (e.g. `protagonist.coins`, `antagonist.coins`), and V1 economy rules (plan 01) spend only from the owning role's pool.

## Gap analysis vs our Phase 0 + V1 needs

| Need | Status | Work required |
|---|---|---|
| Runnable native SM64 | REUSE | Build `env/` in WSL2 (`make MAX_PLAYERS=20`); needs `baserom.us.z64` in `env/` |
| Headless multi-instance sims | REUSE | `HEADLESS=1` build |
| State: pos/vel/health/height/pixels | REUSE | already in struct |
| State: coins, enemy/object list, Mario action, level/area/act, camera, damage events | **DONE (minimal)** | `GAME_STATE_STRUCT` extended (2026-08-12) with `numCoins`, `action`, `levelNum/areaIndex/actNum`, and nearest-8 hostile objects (pos + behavior addr + interactType) filled from `gMarioStates`, `gObjectLists`, `gCurrLevelNum/gCurrAreaIndex/gCurrActNum`; smoke-verified in BOB (enemies reported correctly by interact-type: goombas `INTERACT_BOUNCE_TOP`, koopa `INTERACT_KOOPA`). Camera + telemetry-event rows still to do. |
| V1 enemy data (positions, behaviors, health) | **GAP** | same extension (behaviors readable from our `evil-vs-neuro-64` source) |
| Input richness (V2 needs C buttons, R, L, dpad) | **GAP** | extend `inputStruct` + `update_controllers` |
| Level per instance / runtime switch | REUSE + small | `warp_to_level` exists; expose via Python (add param to `main_func` or export `warp()`) |
| Deterministic reset to condition cell | REUSE + small | `reset()` restarts level; add exported RNG-seed setter + input-prefix replay (Plan 05 mechanism) |
| Recorded input capture | PARTIAL | Python already knows every action; add frame-level recorder + C telemetry for ground truth |
| Death handling / baseline deaths | PARTIAL | provided death handler is "never really die" — good for training, but Deliverable 2 needs real death accounting; make death behavior configurable |
| Telemetry events (damage, coins, KPI) | **GAP** | C-side or Lua-hook event stream (ours to write) |
| Neuro bridge (WebSocket) | **GAP (ours)** | Python bridge between env API and neuro-sdk; context text from state |
| Context generator | **GAP (ours)** | per Plan 07 Deliverable 6 |

## Verdict

**Adopt as the Phase 0 base.** It replaces the "write our own C bridge into sm64ex" effort with a working, proven one that already delivers: native + headless + multi-instance + deterministic-RNG + turn-based step API + Lua modding + RL examples. Our genuinely-new work (canonical schema, V1 state extraction, recorder, telemetry, context generator, KPI grader) is unchanged — it just builds on their base instead of from scratch.

## Risks / verify in Phase 0 spikes

1. **License / reuse terms — DECIDED 2026-08-12: internal tooling; open-source only our own new code.** No LICENSE file anywhere in the repo or `env/` (sm64-AI = all rights reserved for its changes; underlying sm64ex-coop is GPL-2.0). We treat the fork as internal glue — no redistribution of the fork itself — and publish only our own new modules (bridge, schema, context generator, etc.). Revisit if publishing the fork itself ever becomes a goal.
2. **WSL2 build spike — RESOLVED (PASS).** `HEADLESS=1` is broken in this fork; normal GL build + `xvfb-run` works and produces real pixel observations (verified: `(128,128,3) uint8`).
3. **Determinism empirical check — RESOLVED (PASS).** Same input stream from a clean `reset(random_moves=0)` → bit-identical pixels + physics across separate runs and separate DLL instances. Use `random_moves=0` for replay-grade determinism. Lua `os.time` / `srand` sites not observed in the loop. Seed-forcing hook `gOverrideRngPosition` still available for the Plan 05 mechanism.
4. **Multi-instance isolation — PARTIALLY VERIFIED.** Each env copies the DLL to `sm64_<id>` and loads its own; two sequential instances in one process ran clean. N simultaneous instances in one process still to test (spike for the sim harness).
5. **Co-op divergence** — base forces `NT_SERVER` + bot players for multi-Mario; we likely want single-player semantics. Netcode is already inert in the loop (`network_update` commented); confirm no other co-op side effects (save files, config, palettes).
6. **Python deps — RESOLVED.** pettingzoo, gymnasium, pillow, numpy suffice for the env; torch/CleanRL only needed for the Plan 05 training track.
7. **ROM needed to build — RESOLVED.** User-supplied `baserom.us.z64` (sha1 verified 9bef11…) used once for extraction; cached in `.assets-local.txt`, ROM not read on subsequent builds.

## Suggested Phase 0 adjustments (Plan 07)

- Deliverable 1: base = Gumbo64/sm64-AI built in WSL2 (normal GL build + xvfb for headless), verified 2026-08-12.
- Add a Spike 0: license check → WSL2 build → determinism check → minimal `GAME_STATE_STRUCT` extension (add coins + nearest enemies + action + level) → smoke test. **COMPLETE 2026-08-12** — all passed; extension verified (see gap table row).
- Plan 08: promote sm64-AI to CHOSEN base (from "prototype on it first") — spike passed.
