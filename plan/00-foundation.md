# Plan 00 — Foundation: How Neuro Connects to the Game

**Status: DECIDED — Option B (PC port), base chosen: Gumbo64/sm64-AI (2026-08-12). Build/smoke/determinism spike passed. See `plan/09` + `plan/07`.**

This was the gating plan. The decision is made; the remaining items are execution tasks, not open design questions.

## The problem

- `evil-vs-neuro-64` is an N64 ROM decompilation. Neuro talks plaintext JSON over WebSocket and is turn-based/low-APM.
- We need: game state → **text** for Neuro, and Neuro's **actions** → **actual button/movement input**.

## The bridge pattern (agreed everywhere in this project)

```
[Game]  --state text-->  [Bridge (local agent on PC)]  --websocket-->  [Neuro]
  ^                          | high-level actions                              |
  |       executes buttons   |                                                 |
  +-- low-level controller <-+  <--action chosen-- (returned over websocket) --+
```

- **Neuro** = brain (reads text, picks actions). **Bridge + low-level controller** = hands (executes input).

## The decision: Option B — PC port (sm64ex/sm64pc family) + in-game bridge

A native PC build of the decomp, with a C-side state serializer + input injector compiled in; a small local agent handles the protocol and low-level control. OS plan per `06-infrastructure.md`: build/run in WSL2 on the rig.

### Why B over A (emulator + bridge)

| Need | A (emulator) | B (PC port) |
|------|--------------|-------------|
| Accurate per-enemy state (V1) | read from memory, coupling to offsets | direct struct access |
| Exact 30/60fps input (V2) | injection timing is coarse | native, exact |
| Headless sims (Plan 04) | workable but extra layer | first-class |
| V1 systems (modifier/possession) | ROM must be modified anyway → "pure ROM" is moot | same code changes, native build |
| Fork maintenance | smaller surface | bigger surface (we own it) |

### Why "save states" were the last open question — and the answer

The one real advantage of an emulator was snapshot/rewind for the AI eval loop (Plan 05 resets to matched condition cells thousands of times). Options for a port:

1. **True state serialization** — hard and risky: SM64 state lives in `gMarioState`, object lists, camera, level globals, and dozens of static behavior variables. Every system we add (e.g. V1 modifiers) must join the serialization. One miss = corrupt restore. Rejected.
2. **Deterministic replay (chosen)** — we need **determinism** anyway (Phase 0 Deliverable 1) and **input recording** anyway (Plan 05). Reset to a condition cell = reload level + fast-forward replay a recorded input prefix that reaches that cell. Determinism guarantees identical reproduction. No serialization, no per-system maintenance — reuses the recorder. The deciding question becomes "can the port be deterministic?", which is a solved class of problem (fixed 30Hz logic timestep, input read once per logic frame, seeded RNG, no wall-clock in logic).

### Why not C (hybrid)

A second build target (ROM + PC) adds a variable to the noise. The decomp repo stays as reference/behavior source; we do not plan to ship a ROM as a design goal. Revisit only if a real-N64 deliverable ever becomes a requirement.

## "Running the game outside N64 context" — satisfied by B

The PC port family already delivers: 60fps, SDL window, gamepad input, widescreen, no baserom needed at runtime, save files. Not something we build; something we inherit.

## Remaining execution tasks (not design)

- [x] **Port base research (resolved):** **CHOSEN — `Gumbo64/sm64-AI`** (sm64ex-coop fork + Python AI env). It already solves state extraction, per-frame input, multi-instance, level loading, headless, and deterministic RNG — so the "write our own C bridge into sm64ex" effort is inherited instead of built. Built in WSL2 as a dlopen-able shared object, driven by Python via ctypes. Details + spike evidence in `plan/08` + `plan/09`.
- [ ] Determinism work becomes Phase 0 Deliverable 1 (fixed-timestep, input-per-frame, seeded RNG) — **verified empirically 2026-08-12** (bit-identical replays with `random_moves=0`); formalize in the sim harness.
- [x] Smoke test: **PASSED** 2026-08-12 — `SM64_ENV` reset → step → `(128,128,3)` pixel obs + numeric state + reward (see plan 09).

## Exit criteria for this plan

A working smoke test: the game (in whatever runtime) connects to `Randy`, sends a `startup` + one `context`, registers one dummy action, and receives + executes a forced action.
