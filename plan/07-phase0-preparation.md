# Plan 07 — Phase 0: Preparation & Baseline (game, data capture, debug/log, context flow)

**Status: IN PROGRESS — Spike 0 PASSED 2026-08-12 (base built + smoke + determinism verified on Gumbo64/sm64-AI). Deliverables 3–6 all have working slices (schema+logger, recorder+intent workflow, log/event/debug flow, context generator) — see build order below.**

## Purpose

Get a **runnable base game** and the **data/observability foundation** in place *before* V1 systems are built, so that:
1. We can do **baseline assessments** (a control group for later sims and AI evals).
2. **Data capture** (intent-tagged segments) is configured and proven.
3. **Debug + log flow** exists so problems during V1/V2 work are replayable and diagnosable.
4. The **context flow** — turning the store (intent, environment-condition, actions) into readable decision context for the twins — is designed and demoed on real data.

Phase 0 deliberately builds **no** V1 modifier/possession systems and no V2 control systems.

## Prerequisite decision: runtime

Phase 0 requires the game to run, which forced the `00-foundation.md` decision. **DECIDED: Option B — SM64 PC port, built/run in WSL2** (exact-input recording/replay, direct struct access, headless sims; "save states" solved via deterministic level-reload + input-prefix replay — see `00-foundation.md`). **Port base now CHOSEN: `Gumbo64/sm64-AI`** (build + smoke + determinism spike passed — see `plan/09`). Built with the normal GL backend; run headless via `xvfb-run` (`HEADLESS=1` is broken in this fork).

## Deliverable 1 — Runnable base game

- [x] PC-port fork of `evil-vs-neuro-64` built and runnable in WSL2 — **base = Gumbo64/sm64-AI** (`~/sm64/env`, `make -j12 MAX_PLAYERS=20` → `build/us_pc/sm64` ELF shared object, dlopen-able). Human play via WSLg window; sims via `xvfb-run` + normal GL build (audio falls back to `audio_null`).
- [ ] Launch/quit/save workflow documented (how to start a level, exit cleanly, restore state).
- [x] **Determinism check:** same input stream + same seed → identical state trajectory? **YES — bit-identical pixels + physics** from a clean `reset(random_moves=0)` (two fresh processes verified). The default `reset()` does 10 random warmup moves → variance only in a 6×6 cosmetic HUD glyph; physics identical regardless. Sims/comparisons are valid using `random_moves=0`.
- [ ] Note the "stock baseline": unmodified behaviors, no twin systems.

## Deliverable 2 — Baseline assessments

- [ ] **Human reference runs:** a few recorded playthroughs of the test level (recommend Bob-omb Battlefield). Metrics: clear time, deaths, HP lost (by cause), coins collected.
- [ ] **Technical envelope:** CPU/RAM/VRAM usage; max parallel headless instances on the rig; frame pacing consistency.
- [ ] These become the **control group** for `04-balancing-sims.md` and the AI-eval baselines in `05`.

## Deliverable 3 — State extractor + logger (the shared one)

The canonical state serializer, built once and consumed by three things (V1 bridge, sims, gameplay DB):

- [ ] Define the **canonical state schema** (per-frame): player (pos/vel/action/health/coins), environment (surfaces, nearby enemies/objects), context (objective, camera). Version the schema.
- [x] **Field set (Spike 0):** starting from sm64-AI's `GAME_STATE_STRUCT` (pixels, pos/vel, health, heightAboveGround, deathNotice, partner), extended with **coins, nearest enemies, Mario action, level/area/act** — all read from engine structs (`gMarioState`, `gObjectLists`, `gCurrLevelNum/gCurrAreaIndex/gCurrActNum`). **VERIFIED 2026-08-12** in Bob-omb Battlefield (nearest-hostile list correct: goombas `INTERACT_BOUNCE_TOP`, koopa `INTERACT_KOOPA`). Still to add: camera, telemetry events.
- [x] **Roles decision (user, 2026-08-12):** the two playable systems are the **protagonist** and the **antagonist** roles, and their **coin economies are separate** (per-role coin pool, never merged into one global counter). Each system owns its MarioState, so per-player `numCoins` enforces the split at the source.
- [x] **Implement as a single C-side module + a thin serializer; same code path feeds state text (bridge), telemetry (sims), and DB rows.** The C-side struct lives in `src/pc/gfx/gfx_pc.h`; the single serializer is `make_infos` in `sm64_env.py` (canonical per-agent dict), which our `modules/recorder` writes straight to DB rows.
- [ ] Export contract: JSON (for the bridge/Neuro) and compact binary/columnar (for the DB) from one source. — JSON done (DB rows); **columnar/parquet export is a later Milestone (plan 05 M1+)**.

## Deliverable 4 — Recorder & capture workflow (Phase 1 of Plan 05)

- [x] **Demo-recorder backbone wired so a session logs input stream + per-frame state + environment.** `modules/recorder` (this repo) wraps `SM64_ENV`: every `step()` writes raw controller (stickX/stickY/A/B/Z) + action-book index + canonical state to SQLite (`~/sm64/data/gameplay.db`, schema v1). VERIFIED 2026-08-12: `./scripts/record.sh --intent ... --frames N --success 0/1` records, classifies, and stores a segment. Captures per **env-step** (FRAME_SKIP=4 game frames); true per-game-frame input is the C-side demo-recorder upgrade path.
- [x] **Intent-tag workflow:** write intent (`jump_on(goomba_1)`) → record → classify/confirm → store as segment in SQLite. CLI: `--intent --success --notes`. Live human play capture (input injection) not yet wired.
- [x] **Condition fingerprinting computed per segment start** (relative distance to nearest enemy, Mario action/health/pos, level, enemy count) so cells match later. VERIFIED 2026-08-12: same seed → same cell across processes (cells reproducible). **Note:** raw `behavior` addresses are ASLR-relative and differ across processes, so they are excluded from the fingerprint — `interactType` is the semantic classifier; absolute behavior addresses stay in the frame state for offline analysis.
- [ ] **Ollama-assisted labeling hook** (optional, confirmed-by-human): propose label from raw recording.

## Deliverable 5 — Debug + log flow

- [x] **Structured logging:** `modules/log.py` — JSON-lines to a rotating file (`~/sm64/data/logs/<session>.jsonl`, RotatingFileHandler 10MB×5) + console (stderr); every record carries `session_id` and callers add `segment_id`/`agent`/`game_frame`/`event_type`. VERIFIED 2026-08-12.
- [x] **Telemetry events (first version):** `events` table (schema v2, auto-migrated). Deltas derived from the state stream: `damage_taken`, `coin_gained`, `death`, `spawn` (unit-tested); `segment_start`/`segment_end`/`intent_issued` emitted by the recorder; `kpi_scored` reserved for the plan 05 grader. **`damage_dealt` deferred** — no enemy-health source yet.
- [x] **Replayability:** `scripts/replay_segment.py` + `replay.sh` feed the stored raw input stream into a fresh engine process and compare state against the recording. VERIFIED 2026-08-12: 20-frame segment replays **bit-identical** (`max_pos_dev=0`, health/coins match). Any divergence = a reproducible bug.
- [x] **Failure capture (crash):** recorder keeps a ring of the last N steps (default 300); on exception the partial segment is preserved unclassified + the ring is dumped to `~/sm64/data/crash/<session>.last.jsonl`. VERIFIED via forced mid-loop crash. **Hang detection deferred** (needs a watchdog/supervisor wrapper).
- [x] **Debug overlays (dev-only):** `dev/debug_overlay.py` replays a recorded segment from the DB as ASCII (positions/action/health/coins/nearest enemy + a context-preview line standing in for D6). Live overlay while playing deferred until live input capture exists.

## Deliverable 6 — Context flow (decision-support for the twins)

The thing you described: use the store to **write up context** the twins read before choosing. Two inputs, one output:

```
Live state (extractor)   ──┐
                           ├─► Context generator ──► context TEXT for Neuro/Evil
Store history             ──┘    (facts + templates + optional LLM polish)
   (intent, environment-condition, actions)
```

- **Facts from live state:** Mario HP/coins/pos, threats, economy pool (V1), current objective, available actions (this is the "what can I do right now" block).
- **Facts from the store (the informed part):** for the current environment fingerprint, query history —
  - Enemy-master twin (V1): "`furious_march` on Goombas under similar conditions averaged 0.07 dmg/coin; `razor_spikes` 0.15 dmg/coin." → spend advice.
  - Hero twin (V2): "`move_to(star)` succeeded in 4/5 similar starts; `jump_on` failed twice in this cell." → intent advice.
- **Generator:** rules-based templating first (deterministic, cheap); **Ollama-assisted polish** is the upgrade path, still grounded on the facts — never let the LLM invent numbers.
- **Deliverable at Phase 0:** generator + templates produce *sample* context from recorded baseline + store data, reviewed against the real game state for accuracy.

**STATUS (2026-08-12): DONE (slice).** `modules/context/` — `build_facts(state)` (mario hp/coins/pos/action/grounded, level, nearest threats with semantic interact labels, available intent vocabulary, per-role economy note), `query_history(db, cell)` (per-intent success stats for the current condition cell), `render(facts, history, role)` (hero shows a history-backed RECOMMEND line; enemy shows the economy note). Action names + interact labels come from engine headers (`include/sm64.h`, `src/game/interaction.h`). `polish()` is the grounded Ollama hook — Phase 0 delivers rules-based text unchanged. `scripts/context_demo.py` renders sample context from any recorded segment; `dev/test_context.py` unit-tests facts/history/render.

VERIFIED on real data: cell `8b1ff31…` → `jump_on(goomba_1) 1/1`, `move_to(star) 0/2` → `RECOMMEND jump_on(goomba_1)`. Reviewed against real game state (matches overlay positions/hp/coins).

Deferred: live-mode context (needs live input capture), real Ollama polish (numbers-strict grounding enforcement), intent-vocabulary registration per level (plan 05 1.1), enemy-master spend advice (V1 economy exists as placeholder).

## Suggested Phase 0 build order

1. ~~Game build + run + headless mode (Deliverable 1)~~ — **DONE** (Spike 0, 2026-08-12): sm64-AI base built in WSL2, smoke-tested, determinism verified.
2. **State extractor/schema + logger to SQLite (Deliverable 3) — DONE (slice):** `GAME_STATE_STRUCT` + Python mirror extended (coins / nearest enemies / Mario action / level / area / act), canonical serializer (`make_infos`) → SQLite via `modules/recorder`. `./scripts/record.sh --intent "move_to(star)" --frames 20 --success 1` stores a segment end-to-end (verified 2026-08-12).
3. Determinism check + human baseline runs (Deliverables 1→2) — **determinism DONE; baseline runs pending** (needs live input capture).
4. **Recorder + intent workflow (Deliverable 4) — DONE (slice, scripted):** intent → record → classify → SQLite proven. Live/manual play, C-side per-game-frame recorder, Ollama-assist pending.
5. **Log/event/debug flow (Deliverable 5) — DONE (slice):** structured logging, telemetry event stream, bit-identical replay, crash capture, DB-replay overlay all verified 2026-08-12. Deferred: `damage_dealt` (no enemy-health source), hang detection (watchdog), live overlay (needs live input capture).
6. **Context generator + sample contexts (Deliverable 6) — DONE (slice):** `modules/context` facts + history-per-cell + templates; `scripts/context_demo.py` renders sample context from recorded data, reviewed against real state (verified 2026-08-12). Deferred: live mode, real Ollama polish, per-level vocab registration, enemy spend advice.

## Spike 0 results (2026-08-12) — full detail in `plan/09`

- Base: **Gumbo64/sm64-AI** — build PASS, smoke PASS, determinism PASS (bit-identical with `random_moves=0`).
- `HEADLESS=1` is broken in this fork → use GL build + `xvfb-run`.
- Fixed upstream bug: `main_func` ABI (10th arg `char* configLanguage`) — Python now passes `b"English"`.
- Env class is `SM64_ENV` (PettingZoo ParallelEnv API: `step({agent: action})`, no `last()`).
- ROM used once for asset extraction, cached (`.assets-local.txt`); never read again after first build.
- **State extension verified:** `GAME_STATE_STRUCT` + Python mirror extended with coins / Mario action / level+area+act / nearest-8 hostile objects (pos, behavior addr, interactType); smoke-tested in BOB. Enemies classified by interaction type (`INTERACT_BOUNCE_TOP`=stompable, `INTERACT_KOOPA`, `INTERACT_BOUNCE_TOP2`, etc.); behavior addresses are ASLR-relative → classify via module-offset or symbol lookup later.

## Exit criteria for Phase 0

- [ ] Game runs (window + headless) in WSL2; determinism question answered.
- [ ] Human baseline metrics recorded for the test level.
- [ ] Intent-tagged segments flow end-to-end into SQLite via the recorder.
- [ ] Event/log/debug flow operational; a bug found later can be replayed from logs.
- [ ] Context generator emits accurate sample contexts from live + store data.
- [ ] `data/` layout on the rig + sync-to-TheBarracks (Plan 06) is live.

## Open questions / decisions

- [x] Confirm runtime = PC port in WSL2 (updates `00-foundation.md`). **CONFIRMED — base chosen: Gumbo64/sm64-AI.**
- [ ] Test level for Phase 0: Bob-omb Battlefield? (dense enemy variety, good for capture breadth)
- [ ] Log/DB retention defaults (size caps + rotation) so Phase 0 data doesn't balloon.
- [ ] Context generator: rules-only for Phase 0, or include Ollama polish from the start?
