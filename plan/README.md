# Plan Folder — README

This folder is where we plan before we build. **Nothing here is implemented yet.**

## How this folder works

1. Each feature gets its own numbered `.md` file.
2. Write the plan first, review with the user, only then move to implementation.
3. Keep plans in this folder updated as decisions change (status at the top of each file).
4. Pitfalls/lessons from execution get recorded in `../ai-notes.md`; structural facts go in `../general-notes.md`.

## Current plans

| File | Topic | Status |
|------|-------|--------|
| `00-foundation.md` | Architecture decision: HOW Neuro connects to the game | **DECIDED** — Option B (PC port); port-base research open |
| `01-enemy-possession.md` | V1 — Neuro as Master of Enemies (AI modifiers + possession + coin economy) | **ACTIVE FOCUS** — design in progress |
| `02-player-control.md` | V2 — Neuro/Evil controls the main character | PARKED — revisit after V1 (will be fed by Plan 05) |
| `03-versus-mode.md` | V3 (optional) — Evil vs Neuro, both systems at once | IDEA — depends on V1+V2 |
| `04-balancing-sims.md` | Balancing sims + telemetry (V1 economy data) | DRAFT — parallel track |
| `05-data-db-and-ai-player.md` | Intent-tagged gameplay DB + KPI-graded trained AI player (path to V2) | DRAFT — parallel track |
| `06-infrastructure.md` | Where things run: rig (interactive/GPU) vs TheBarracks (batch/storage) | **RECOMMENDATION** — needs decision |
| `07-phase0-preparation.md` | Phase 0 — runnable base game, baseline, data capture, debug/log, context flow | **IN PROGRESS** — Spike 0 PASSED (base built + determinism verified); schema extension active |
| `08-inventory-and-reuse.md` | Inventory (have/need/create) + reuse research: sm64-AI, port bases, Neuro SDKs, fake-Neuro | **COMPLETE** — biggest find: Gumbo64/sm64-AI (state extraction + RL env already exists) |
| `09-sm64-ai-assessment.md` | Deep assessment of Gumbo64/sm64-AI as the Phase 0 base (cloned & read) | **VERDICT — ADOPTED** (2026-08-12): build + smoke + determinism spike passed; state-schema extension in progress |
| `10-repo-layout-and-delivery.md` | Repo layout + delivery prep: engine vs project repo, patch workflow, pinning | **DECIDED** — in execution |

## Priority (decided)

**Three parallel tracks.**

1. **V1 first** — Neuro as Master of Enemies. Enemy AI modifiers map naturally onto turn-based choices (a modifier choice = a turn), so V1 is the low-hanging fruit and the best way to learn the pipeline.
2. **Data/AI track in parallel (Plans 04 + 05)** — record an intent-tagged gameplay DB, train a KPI-graded young AI, evolve it into a command-based player. This is the path that eventually lets the twins play as the main character.
3. **Phase 0 preparation (Plan 07)** — build the base game, stand up baseline assessments, data capture, debug/log flow, and the context flow, all *before* twin systems exist. This unblocks tracks 1 and 2.

Both tracks share the **state extractor / telemetry emitter** (one implementation, three consumers: V1 bridge, balancing sims, gameplay DB).

## The big open questions

1. ~~**Runtime**~~ — **DECIDED**: Option B, PC port (`00-foundation.md`). **Port base DECIDED: Gumbo64/sm64-AI** (spike passed 2026-08-12, `plan/09`).
2. **V1 economy numbers**: income rate, modifier costs, stack caps (tunable during V1 playtest). Note: coin pools are **per-role** (protagonist vs antagonist), never merged.
3. **Which character in V2**: Neuro, Evil, or selectable per session? (deferred with V2)
4. **VS matchmaking (V3)**: two websocket connections routed by `characterId` (deferred).
5. **Infrastructure split** (rig vs TheBarracks): recommendation in `06-infrastructure.md` — confirm before Phase 0 starts.

Phase 0 (`07-phase0-preparation.md`) has **started** — Spike 0 passed; infrastructure split confirmed in `06-infrastructure.md`.

## Workflow reminder

- Always test with Randy (`neuro-sdk/Randy/`) before the real Neuro.
- One repo at a time during execution; keep a build that runs.
- Update plan status + `ai-notes.md` as we learn.
