# AI Notes — Pitfalls & Reminders

Working notes for AI agents (and humans) operating on this project. Update this file whenever a new pitfall or hard-won lesson appears.

## Repo / Workspace

- Two repos live side by side under `C:\evil_vs_neuro_64`:
  - `evil-vs-neuro-64/` — Super Mario 64 N64 decompilation (base is `n64decomp/sm64`).
  - `neuro-sdk/` — Neuro-sama SDK (API spec + Unity/Godot SDKs + Randy test bot).
- `evil-vs-neuro-64` is a **fork**. Never push to the upstream SM64 repo. Treat it as our scratch space for modifications.
- `neuro-sdk` should be treated as **reference only**. Do not modify it; build our integration outside of it.

## Building the Game

- This is a **N64 ROM decompilation** targeting MIPS. It does NOT build natively on Windows.
  - Build is done in **WSL** (Ubuntu/Debian) or **Docker**. See README's Quick Start.
  - Requires `baserom.us.z64` (or jp/eu/sh/cn) placed in the repo root for asset extraction.
  - `make VERSION=us -j4` → outputs `build/us/sm64.us.z64`.
- **Windows pitfall:** keep full repo path under 255 characters or the build breaks. `C:\evil_vs_neuro_64\evil-vs-neuro-64` is fine.
- Source is C89-style. If we modify game code for match-decomp purposes the ROM must still hash-match unless we build with `COMPARE=0`. For our integration we will run `COMPARE=0` / `NON_MATCHING` — we are NOT restoring 1:1.
- The repo tracks 5 region builds (jp/us/eu/sh/cn). Standardize on **US** for anything we do.

## Neuro SDK Realities

- Neuro is a **turn-based, text-in / text-out** API. SM64 is **real-time**. This is THE core tension of the project.
  - Correct pattern: Neuro makes **high-level decisions** (text), and a **local controller** performs **low-level execution** (button presses / movement). Never try to make Neuro do 60fps input.
- Websocket messages are **plaintext JSON**, never binary.
- `action/result` must be sent **as soon as an action is validated** — Neuro blocks waiting. Validate first, send result, then execute.
- If `action/result.success` is `false` on a forced action, Neuro retries the whole force. To reject without retry, return `success: true` with an error `message`.
- Only **one** `actions/force` can be in flight at a time.
- `data` from Neuro may be **malformed JSON or schema-noncompliant**. Always validate before executing; return failure if invalid.
- The `startup` ack includes `characterId` (`neuro` vs `evil`) and `displayName`. Use this to route the correct twin — required for V3.
- Only register **actions she can actually do**. Over-registration confuses her. Unregister when a state/context doesn't allow an action.
- SDKs are optimized for turn-based games (see neuro-sdk README "Information" section). Real-time games need the high-level/low-level split.

## Chosen Base: Gumbo64/sm64-AI (WSL2 spike lessons, 2026-08-12)

- **Build:** `cd ~/sm64/env && make -j12 MAX_PLAYERS=20` → `build/us_pc/sm64` (ELF shared object, dlopen-able). Needs `libgl1-mesa-dev` on top of sdl2/glew/asound2/png.
- **`HEADLESS=1` is BROKEN in this fork** — forces `RENDER_API=DUMMY`, but `gfx_opengl.c` compiles unconditionally and then has no GL headers → build error. Use the **normal GL build + `xvfb-run -a -s '-screen 0 640x480x24'`** for headless. Audio auto-falls-back to `audio_null` (harmless ALSA warnings).
- **ABI bug we fixed:** C `main_func` takes **10 args** (10th = `char* configLanguage`); Python passed 9 → garbage pointer → SIGSEGV in `djui_language_init`. Fixed `sm64_env.py` binding to pass `b"English"`. If `SM64_ENV(...)` crashes at init, check the arg count first.
- **Env class is `SM64_ENV`** (not `sm64_env`), PettingZoo **ParallelEnv** API: `reset()` → `(obs, infos)`; `step({agent: action})` → `(obs, rew, term, trunc, infos)`. No `last()`.
- **Determinism:** `reset(random_moves=0)` + identical action sequence → **bit-identical pixels + physics** across separate processes. Default `reset()` runs 10 unseeded random warmup moves → variance only in a 6×6 cosmetic HUD glyph; physics identical. Use `random_moves=0` for replay-grade determinism.
- **ROM is one-time bootstrap:** `env/extract_assets.py` extracts 1706 PNG + 223 AIFF + 135 M64 once, cached in `.assets-local.txt`; ROM (sha1 `9bef1128717f958171a4afac3ed78ee2bb4e86ce`) not read again on later builds.
- **WSL2 quirks:** run root via `wsl -u root` (no sudo config). WSL can be unresponsive right after boot/power events — retry. Python is 3.14 (PEP 668): create venv, `pip install pettingzoo gymnasium pillow numpy` inside it.
- **State extension (2026-08-12):** `GAME_STATE_STRUCT` now also exposes `numCoins`, `action`, `levelNum/areaIndex/actNum`, and nearest-8 hostile objects (`enemyX/Y/Z`, `enemyBehavior`, `enemyInteractType`). Mirror changes in BOTH `sm64_env.py` copies and in `src/pc/gfx/gfx_pc.h`; C struct and Python `_fields_` must stay in lockstep order. Enemies are filtered by `oInteractType & (INTERACT_DAMAGE|KOOPA|KOOPA_SHELL|BULLY|FLAME|MR_BLIZZARD|BOUNCE_TOP|BOUNCE_TOP2|UNKNOWN_08)` (goombas are `INTERACT_BOUNCE_TOP`). **Behavior addresses are ASLR-relative** — don't hardcode them; subtract the module base (or resolve symbols) before classifying.
- Keep a fix in sync in BOTH copies if you edit `sm64_env.py`: `C:\evil_vs_neuro_64\sm64\env\` and `~/sm64/env/`.

## SM64 Codebase Notes (things that bite)- Enemies are driven by **behavior scripts** (`bhvGoomba`, `bhvBoo`, ...) in `src/game/behaviors/` and actor behavior C files. To give Neuro "moves", we map her chosen action to a behavior-state trigger, not to hand-authored animations.
- Player input is read from `gCurrLevelNum`/`gControllers` in `src/game/` — the global controller structs (`gPlayer1Controller`) are what a local input-injector would write to.
- Mario's state machine lives in `mario_actions_*.c` (`src/game/mario_actions_moving.c`, `_airborne`, `_stationary`, `_submerged`, `_automatic`, `_object`, `_cutscene`). Any "control Mario" layer must respect `gPlayer1Controller->buttonPressed/held` semantics.
- HUD/coin counters: `src/game/hud.c` and `src/game/ingame_menu.c`. Coin economy (V1) will hook here.
- Object spawning: `spawn_object.c` / `object_list_processor.c` and behavior `spawn` infrastructure. Spawning enemies/hurdles (V1 economy spend) uses this.
- Saving/loading: `src/game/save_file.c`. Do not corrupt save behavior; keep Neuro features session-scoped unless we intentionally extend save data.

## Data / AI Track Pitfalls (Plans 04 & 05)

- SM64 game logic ticks at **30fps**, not 60. Record one sample per *game frame* (not render frame) or input/state pairs will drift.
- **Determinism** is everything for balance sims: fixed seed + identical input stream per bot run, or runs aren't comparable. SM64's demo/input recording infrastructure (`enhancements/record_demo.patch`) is the natural carrier for this.
- **"Save states" = determinism + input replay (decision in `00-foundation.md`).** Reset to any condition cell = reload level + fast-forward a recorded input prefix. Hand-serializing SM64 state is a maintenance trap (state is scattered across statics/objects). Determinism is therefore the linchpin of the AI-eval loop — it must be solved in Phase 0.
- The **state extractor is shared**: one implementation, three consumers (V1 bridge state text, balance-sim telemetry, gameplay DB). Build it once, reuse everywhere — don't write three parallel serializers.
- The gameplay DB is a *lot* of data but manageable: 30fps × ~6k frames per level clear × 1,000 runs ≈ 5–6M rows; SQLite is fine locally.
- Behavioral cloning a full platformer player is **hard**. Expect the first policy to be a bad player — that's a success (pipeline proven, sim coverage gained). Narrow the problem with per-skill policies, not one giant model.
- The trained policies are **not** the thing that talks to Neuro. Neuro stays text-in/text-out (brain); policies execute buttons (hands); the command layer (Plan 05 Layer 3) is the glue.

## Infrastructure Facts (Plan 06)

- **Rig (this PC):** i5-10400 (6c), 64GB RAM, RTX 3060 12GB, ~1TB free, Windows 11 + WSL2 Ubuntu (stopped by default), **no Docker installed**, ollama running (mistral, qwen3-coder:30b, gemma3:12b). Interactive/GPU work lives here.
- **TheBarracks (Debian 13, `192.168.100.60`):** 4 cores, 7.6GB RAM, **no GPU**, Docker 29 + Portainer + restic → OneDrive backups. Batch/storage work lives here. See `C:\TheBarracks\ai-notes\system-context.md`.
- Division of labor decided in `plan/06-infrastructure.md`: rig = recording + GPU training + ollama; TheBarracks = headless sims + DB/artifacts + Randy + backups.
- **No dual-boot yet.** WSL2 covers Linux needs (game build, PyTorch/CUDA). Reconsider CachyOS only if WSLg rendering or CUDA-in-WSL proves flaky.
- **Pitfalls:**
  - WSL2 ↔ Windows localhost forwarding is built in (game in WSL2 can reach ollama on Windows and TheBarracks over LAN directly).
  - VRAM is shared: ollama sits at ~4.7GB of the 12GB. Training while ollama serves is fine at our scale but budget it.
  - Training env = plain venv/conda in WSL2 (requirements.txt). Docker stays a TheBarracks thing — no Docker on the rig.
  - Ensure TheBarracks restic backup list includes the gameplay DB + artifact paths once they exist.

## Process Reminders

- This is a **plan-first** project. New ideas go into `plan/` as `.md` BEFORE any code is written. See `plan/README.md`.
- Keep `ai-notes.md` (pitfalls) and `general-notes.md` (structure) current as we learn.
- Test Neuro integration with **Randy** (`neuro-sdk/Randy/`) before using the real Neuro.
- When a plan moves to execution: modify one repo at a time, keep a working build, and update the plan status.
