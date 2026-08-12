# Plan 03 — V3 (Optional): Evil vs Neuro, Head to Head

**Status: IDEA — DRAFT. Depends on V1 and V2 being built.**

## Concept

Both twins in one game session, using the two systems from `01` and `02`:
- One twin **drives Mario** (the V2 control system) — the **protagonist** role.
- The other twin **controls the enemies** (the V1 possession system) — the **antagonist** role.

They are literally playing against each other: the antagonist tries to stop the protagonist from clearing the level; the protagonist tries to finish despite the interference.

**Roles (user-confirmed 2026-08-12):** the two playable systems are the **protagonist** and the **antagonist**. Coin economies are **per-role and separate** — two distinct pools, never merged. Role assignment (which twin gets which role) is a config flag per session; the twins are symmetric in capability.

## Routing two twins

- The bridge opens **two websocket connections** (one per twin).
- The `startup` ack's `characterId` tells us who is who — route actions to the correct system:
  - `neuro` → assign one role, `evil` → the other (fixed assignment: e.g. Neuro = protagonist, Evil = antagonist).
- Role swap must be trivial (config flag) — the twins are symmetric in capability.
- **State/context view is role-specific:** each twin sees its own role's coin pool + state (e.g. protagonist sees Mario HP/coins/objective; antagonist sees its economy pool + threat board), never the other pool's balance.

## Which pieces get reused

| Piece | From | Reused as |
|-------|------|-----------|
| Possession + economy + spawner | V1 | antagonist twin's system |
| Intent executor / low-level controller | V2 | hero twin's system |
| State extractor | V1+V2 | shared, role-specific view |
| Turn pacing | V1+V2 | per-twin, independent |

## Interaction rules (to design)

- Do the twins act on the **same clock** (one turn each, alternating) or independently (hero acts continuously, antagonist reacts on her economy)?
- Antagonist interference is already the economy: damage, spawned enemies, hurdles. Do we add direct "possess = counter for X seconds" vs. pure spend?
- Winning conditions: hero clears level to win; antagonist wins by draining hero's lives / stopping a clear for a time limit.
- Fairness: antagonist's budget (coins) should scale to avoid a hopeless or trivial match.

## Open questions / decisions

- [ ] Is live vs. mode even feasible with Neuro's latency (two connections, forced actions)? Prototype the routing with Randy first.
- [ ] Simultaneous turn pacing or alternating turns?
- [ ] Role assignment: fixed or user-chosen per session?
- [ ] Do we need a third controller to referee (time limits, coin caps)?

## Exit criteria for V3

- Two Randy connections, one per role, running a full act: hero attempts objective while antagonist spends coins to stop her — end-to-end with validation.
- A live match with real Neuro (both twins) that finishes one level with a winner.
