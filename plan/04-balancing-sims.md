# Plan 04 — Balancing Sims & Telemetry (data for the V1 economy)

**Status: DRAFT — parallel track to V1. Nothing implemented.**

## Purpose

V1's economy (income rate, modifier costs, durations, caps) is currently guesswork. This plan makes it **data-driven**: run many scripted playthroughs under randomized modifier configs, measure outcomes, and use the numbers to tune the economy.

## What we measure per run

| Metric | Meaning |
|--------|---------|
| Clear time / clear? | Did Mario beat the level under this config? |
| Mario HP lost (total + by cause) | enemy, fall, hazard |
| Neuro coins earned | damage-derived income + passive trickle |
| Neuro coins spent | by category (modifier / possession / spawn / hurdle) |
| Coin pool over time | did she run dry (pressure) or hoard (no pressure)? |
| Modifier value | damage-dealt-per-coin for each modifier (cost-effectiveness) |
| Deaths | lives lost by Mario |

Aggregates across runs: **win rate per config**, mean damage per modifier combo, cost-efficiency ranking of modifiers, "pressure curve" (pool hitting zero mid-level).

## The harness

```
[Config sweep] → [Scripted Mario bot] + [Randomized Neuro policy]
                        │
                        ▼
              [Game run (headless)]  ── emits telemetry events ──► [Event log → SQLite]
                        │
                        ▼
              [Summary stats + tables/plots]  → tune economy data in V1
```

- **Scripted Mario bot**: rule-based (waypoints + obstacle avoidance) plays the level deterministically. This is a *placeholder player* — later it can be replaced by the trained AI from `05-data-db-and-ai-player.md`.
- **Randomized Neuro policy**: a stub that acts like Neuro — picks random legal modifier/spend actions on a turn cadence. (We test the *economy*, not her intelligence, in sims.)
- **Telemetry events** are emitted by the same state extractor the V1 bridge uses (`get_status`), so there is one source of truth.

## Sweep methodology

1. Baseline: no modifiers → record clear rate/time.
2. Single-modifier runs → cost-effectiveness per modifier.
3. Stacked configs (2–3 modifiers) → interaction effects, cap check.
4. Economy sweep: vary income rate and costs across a grid → find parameter sets where:
   - win rate stays in a target band (e.g. 40–70%) under max legitimate pressure,
   - Neuro's pool trends to zero across a level (spending pressure) but never soft-locks her,
   - strongest modifier per coin doesn't dominate everything.

## Determinism & parallelism (influences `00-foundation.md`)

- Comparable runs need deterministic gameplay: fixed seed + identical input stream per bot (SM64's demo/input recording makes this natural).
- Parallelism: many runs per config → **headless multi-instance** is a big win. This strengthens the case for the **PC port (Option B)** over emulator (Option A), where headless batch running is much easier. See `00-foundation.md`.

## Outputs

- `data/balancing.db` — per-run telemetry (SQLite).
- `data/balancing/summary_<sweep>.csv` — aggregated stats.
- Written tuning conclusions folded back into `01-enemy-possession.md` economy table.

## Dependencies

- `00-foundation.md` runtime decision (PC port preferred for headless sims).
- A deterministic Mario bot (rule-based first; swap in trained policy later).
- The V1 state extractor / telemetry emitter (built once, reused by bridge + sims + data DB).

## Milestones

1. Telemetry emitter + event log → SQLite.
2. Deterministic scripted bot for 1–2 levels.
3. Baseline + single-modifier sweeps → modifier cost-effectiveness table.
4. Economy grid sweep → recommended economy numbers for V1.

## Open questions / decisions

- [ ] Target win-rate band for "max legitimate pressure" (proposal: 40–70%).
- [ ] Number of runs per config for statistical confidence (start ~50).
- [ ] Which 1–2 levels to sim first (recommend Bob-omb Battlefield, Whomp's Fortress — early, diverse enemy counts).
