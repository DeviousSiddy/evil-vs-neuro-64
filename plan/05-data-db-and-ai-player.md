# Plan 05 — Gameplay Data DB + Trained AI Player (path to the twins as main character)

**Status: DRAFT — parallel track to V1. Runs concurrently with V1; feeds V2. Nothing implemented.**

## The idea (confirmed + sharpened)

While V1 is built, we record a **DB of (intent, environment, actions)** from real gameplay, train a **goal-conditioned AI** to map `(state, intent) → actions`, grade it on KPIs, and use the grades to drive more collection and relearning (DAgger-flavored). The result is a **command-based AI player**: Neuro/Evil picks intents in text; the trained policies execute them as buttons.

This is the missing bridge between Neuro's text actions and real-time platforming.

## Architecture (three layers, building up)

```
Layer 3  Command-based player   — Neuro/Evil text intents (V2) → selector → skill
Layer 2  Goal-conditioned policies — (state, intent) → actions   [the "young AI"]
Layer 1  Intent-tagged frame DB   — (intent, env-condition, actions) training data
```

Layer 1 feeds Layer 2; Layer 2 executes Layer 3. **V2 becomes "Neuro intents + trained hands"** instead of hand-writing a platformer AI.

## Phase 1 = the capture system (your workflow, formalized)

The goal of Phase 1 is exactly what you said: a **bunch of intent + environment + action captures**, and a metric that tells us when we have enough, with enough breadth.

### 1.1 The intent grammar

Intents are structured, so they can be matched to environment conditions later:

```
<verb>_<target>[=arg]
jump_on(goomba_1)        move_to(star)          attack(koopa_2)
collect(coin_3)          avoid(bullet_bill_1)   ground_pound_on(platform_2)
climb(ledge_5)           swim_to(whirlpool_4)   wait(2s)
```

- **Verb vocabulary** is registered per level/context (this doubles as the V2 action vocabulary — one source of truth).
- **Targets** are resolved to a specific enemy/object instance at record time (`goomba_1` = that run's live object).

### 1.2 The capture workflow (human-in-the-loop, your steps)

```
1. WRITE INTENT   — you classify a start: "jump_on(goomba_1)"
2. RECORD         — you play the segment; inputs + player state + environment logged per frame
3. CLASSIFY       — you confirm/label the record set on completion:
                      intent = jump_on(goomba_1), success = TRUE/FALSE, notes
4. STORE          — segment saved: (intent, env-condition at start, state-seq, action-seq, meta)
```

- The demo recorder in the repo (`enhancements/record_demo.patch`) is the recording backbone; the state logger (shared with V1/sims) fills in the state/env side.
- **Ollama assists step 3** (optional): an LLM proposes a label from the raw recording (e.g. "looks like `jump_on` + `move_to`"); you confirm or correct. Speeds up classification, keeps you in control.

### 1.3 Environment-condition fingerprinting

Each segment is tagged with its **starting environment condition** — the compact vector the policy will be evaluated under later:
- Mario: position relative to target, distance to target, action state, grounded, health
- Target: type, behavior state, distance/heading from Mario
- Locality: floor type, region, nearby objects

Segments with similar fingerprints = one **condition cell**. Evaluation (below) runs in matched cells.

## Layer 2 — The young AI (goal-conditioned behavioral cloning)

- **Task:** `(feature_vector(state), intent_embedding) → button outputs`. Intent is a condition, not a footnote.
- **Approach:** supervised BC on the labeled segments:
  1. Feature vector from Layer-1 state (~30–60 floats) + a small intent embedding.
  2. Small MLP baseline (sklearn → PyTorch, agreed).
  3. Outputs: stick (regression) + buttons (classification).
- **Expectation:** first policy is a *bad player*. That is a success — pipeline proven, sim coverage gained (`04`).
- Grading is what makes it more than blind BC (below).

## KPI-graded evaluation + relearning loop (your grading idea)

```
Evaluate: for each (intent, condition-cell):
    give policy the intent, run it in a matched starting state (Goomba_1 close, etc.)
    grade on KPIs:
      GOAL   — did the objective complete within T frames?        (stomp detected / reached target)
      SPEED  — frames-to-success (normalized)                     (fast = better)
      INPUTS — total inputs used (button presses + stick changes) (efficient = better)
    score = weighted combo; aggregate per cell
Relearn:
    low-scoring cells → priority targets for new captures (DAgger)
    you replay those failures with intent labels → retrain → re-evaluate
    track learning curves per cell
```

This is **KPI-gated data aggregation**: grades decide *where* to collect next, and the loop closes the "young AI → relearn" cycle you described.

## "When are we comfortable?" — dataset sufficiency metrics

A **readiness score** per intent (and overall), thresholded:

| Metric | Comfort target (proposal) |
|--------|---------------------------|
| Coverage | every seed intent has ≥ 3 distinct condition cells |
| Breadth | each cell ≥ 50 successful segments (or ≥ 20k frames) |
| Performance | eval success ≥ 80% per cell, stdev < 10% across cells |
| Stability | learning curve plateaued (Δscore < 2% over last N segments) |
| Quality | ≥ 90% of labeled segments verified-success; low near-dup ratio |

Comfort = all thresholds met. Level-scale comfort (e.g. "comfortable on Bob-omb Battlefield") = all intents in that level's vocabulary meet the targets. These numbers are a starting proposal — we tune them as the loop runs.

## Storage & training layout

- `data/gameplay.db` (SQLite) — segments, intents, condition cells, eval results. Versioned schema + training-loader views. Columnar (parquet) export per training batch.
- Trained models + eval logs are artifacts (see `06-infrastructure.md` for where they live).

## How this feeds the other plans

| Plan | Contribution |
|------|--------------|
| `01-enemy-possession.md` (V1) | shared state extractor + telemetry; trained player becomes the sim bot |
| `04-balancing-sims.md` | rule bot now, trained policy later = realistic player in balance sims |
| `02-player-control.md` (V2) | Layer 3 IS V2's control system; intents here = V2's action vocabulary |
| `03-versus-mode.md` (V3) | one twin drives the hero (this system), other drives enemies (V1) |

## Milestones (parallel with V1)

1. **M1 — Recorder+DB+intents:** demo recorder + state logger → SQLite; intent grammar + capture workflow usable. First 100 tagged segments.
2. **M2 — Baseline policy:** feature + intent vector, small MLP; can `move_to(star)` on flat ground.
3. **M3 — First eval loop:** KPI grader in matched condition cells; learning curves working end-to-end.
4. **M4 — Skill set:** `move_to`, `jump_on`, `attack`, `collect` policies meet readiness thresholds in a test level.
5. **M5 — Command layer:** selector accepts Neuro/Evil intents → V2's low-level controller.

## Realism guardrails (keep expectations honest)

- **This is the long pole.** SM64 is famously hard to imitate. M1–M3 are the real test; if the baseline barely moves, per-skill policies + the KPI loop still narrow the problem.
- **Volume > cleverness** early: more varied labeled segments beat a fancier model.
- The DB is useful even if training stalls — it is our best debugging/analysis asset (replay any frame, inspect any state).
- **Human labeling is the bottleneck** — Ollama-assisted labeling keeps it manageable; never trust auto-labels unconfirmed.

## Dependencies

- `00-foundation.md` runtime decision (PC port strongly preferred: exact-input recording + replay).
- The V1 state extractor (one implementation, three consumers: bridge, sims, DB).
- `06-infrastructure.md` — machine/OS split and where data + training live.

## Open questions / decisions

- [ ] Confirm intent vocabulary for the first test level (recommend Bob-omb Battlefield: move_to, jump_on, attack, collect, avoid, ground_pound_on).
- [ ] Accept the sufficiency thresholds above as starting targets?
- [ ] KPI weights: goal/speed/inputs weighting (start 60/20/20?).
- [ ] Storage format now (SQLite) vs straight to parquet.
- [ ] Ollama-assist for labeling: which model (gemma3:12b vs qwen3-coder) and confirm human confirmation stays mandatory.
