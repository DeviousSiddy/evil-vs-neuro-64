# Plan 01 — V1: Neuro as "Master of Enemies" (AI Modifiers + Possession)

**Status: DESIGN IN PROGRESS — V1 is the active focus. V2 deferred until V1 is solid.**

## Concept (confirmed direction)

Neuro plays as the **antagonist / difficulty director**. She does not pilot enemies at 60fps. Instead the game gives her a turn-based menu of **enemy AI modifiers** — knobs that bend the existing enemy AI — which she purchases with **coins she earns from damage dealt to Mario**.

- **AI modifiers** = the cheap, passive way to shape difficulty (speed, aggression, damage, health, spawns).
- **Possession** = the expensive, direct override: for a short time Neuro takes direct control of one enemy and forces its special moves.
- **Spawns / hurdles** = the coin sink for reinforcements and static traps.

This works because the base game already has competent enemy AI. Neuro is choosing *which difficulty to dial*, not steering a character frame-by-frame.

## The turn-flavored loop (how the real-time game stays turn-based)

```
[Game running in real time]
        │
        ▼ every 1–2s and on events: push STATE TEXT
        │   Mario: HP, coins, pos | threats on screen | Neuro's coin pool | active modifiers (with remaining time)
        ▼
[Neuro reads text, picks ONE action from her menu]
        │   (e.g. "add modifier furious_march to goomba #2")
        ▼
[Game validates + applies the modifier as a persistent behavior flag]
        │   ──────────────────────────────► game keeps running during her decision
        ▼
[Action result sent back, economy updated, next state push queued]
```

Key rules that keep it turn-based-friendly:
- Game never stops for her to think; modifiers are **persistent effects with durations**, so real-time play just continues under the new difficulty.
- One decision in flight at a time (matches the "one `actions/force` at a time" API limit).
- If she stalls or a force fails, **nothing breaks**: effects simply expire and enemies return to base AI.

## Coin economy (design)

| Event | Effect |
|-------|--------|
| Mario loses 1 HP (enemy, fall, hazard) | Neuro earns **5 coins** |
| Small passive trickle | +1 coin per 10s (so she is never fully stuck) |
| Apply a modifier (per 30s duration) | **10–20 coins** depending on strength |
| Possess an enemy (30s override) | **50 coins** |
| Spawn an enemy reinforcement | **30 coins** |
| Spawn a hurdle / trap | **25 coins** |

- Balance display: coin pool + each active modifier's remaining seconds appear in every state push.
- Tuning knobs: the conversion rate, durations, and stack caps are data, not code. Start generous and tune from playtests.
- Persistence: session-only in V1.
- **Per-role coin pools (user-confirmed 2026-08-12):** coins are a **per-role** resource. The two playable systems are the **protagonist** and **antagonist** roles (Neuro/Evil, assignment configurable per session). The antagonist's modifier/possession pool and the protagonist's pool are **separate** — never merged into one global counter. In V1's single-system layout, Neuro (antagonist) spends from the antagonist pool; the Mario-side protagonist coins are a distinct pool. See `plan/09` "Roles & coin separation".

## Enemy AI modifier catalog (the core content)

A modifier = `{ name, description, target, stack cap, duration, cost, what it changes }`.
The catalog is data we maintain per enemy. Examples to seed it:

### Mobility / Positioning
| Modifier | Effect |
|----------|--------|
| `furious_march` (Goomba) | +40% walk speed |
| `moonjump` (any) | higher hop/jump arcs |
| `patrol_expand` | doubles chase/patrol radius |
| `homing` (Bullet Bill) | bends flight toward Mario |

### Aggression / Targeting
| Modifier | Effect |
|----------|--------|
| `brazen` (Boo) | chases even while looked at |
| `grudge` (any) | locks onto Mario, ignores bait/decoy |
| `berserk` (Bully) | charges more frequently, wider wind-up |

### Combat / Lethality
| Modifier | Effect |
|----------|--------|
| `razor_spikes` (Spiny) | stomp now also deals contact damage |
| `flaming_shell` (Koopa) | shell impact deals 2 dmg |
| `overclock` (Thwomp) | faster rise/slam cycle |
| `double_barrel` (Snufit) | fires 2 shots per volley |

### Defense / Survivability
| Modifier | Effect |
|----------|--------|
| `iron_hide` (Goomba) | needs 2 stomps |
| `armored` (Spiny) | immune to stomp; kick/throw only |

### Spawn / Availability
| Modifier | Effect |
|----------|--------|
| `reinforce` (any) | +1 extra copy of that enemy |
| `respawn` (any) | re-pops 5s after death |

Rules: modifiers stack up to a cap (e.g. 3 per enemy); stronger modifiers cost more; some are mutually exclusive (e.g. `armored` blocks `razor_spikes`).

### Possession ("direct override")

The one real-time-ish mechanic, kept simple: Neuro pays to possess an on-screen enemy for 30s. While possessed, the enemy executes a short command sequence Neuro can queue (chosen from that enemy's **move inventory** — the behavior-script catalog from `general-notes.md`): `advance` → `use_special_move` → `retreat` → `release`. The game's behavior systems still animate it; Neuro only queues commands. This is the "buy another possession to keep going" loop.

## Registered actions (Neuro's menu)

- `add_modifier` — params: `enemy_id`, `modifier_name`
- `remove_modifier` — params: `enemy_id`, `modifier_name`
- `possess` — params: `enemy_id` (costs coins, 30s)
- `command_possessed` — params: `command` (`advance`|`use_special_move`|`retreat`|`release`)
- `spawn_enemy` — params: `type` (from a whitelist)
- `spawn_hurdle` — params: `type` (chain chomp, spike trap, breakable wall)
- `get_status` — forces a fresh state push (catch-up if she lost track)

Every action: JSON schema, validation, immediate `action/result` per API rules (validate → respond → execute).

## State text format (design sketch)

Keep it compact — this is what Neuro "sees":
```
EVIL-VS-NEURO 64 — Master of Enemies
Your coins: 34
Mario: HP 3/8, coins 12, pos (x120,z340) — level: Bob-omb Battlefield
Threats:
  #1 Goomba (pos 118,335) — armed: furious_march (18s left)
  #2 Bullet Bill (pos 300,90) — armed: homing (12s left)
  #3 Thwomp — base AI
Active modifiers: 2/5 slots. Spawn queue: empty.
Possible actions: add_modifier, possess, spawn_enemy, spawn_hurdle, get_status
```

## Difficulty design (how modifiers map to "fun hard")

- **Pacing curve**: early level = cheap defensive modifiers (iron_hide); mid = aggression; late = lethality. Cost gates this naturally.
- **Fairness guard**: total modifiers on screen capped (e.g. 5), so Neuro can't stack the whole level to unfair.
- **Player counterplay**: Mario can "de-arm" a modifier by killing the target enemy (modifier dies with it). Possessed enemies telegraph heavily (glow / color shift) so the player knows who to focus.
- **Fallback AI**: if a force fails or she disconnects, modifiers tick down and expire; enemies resume base behavior. Game is always beatable solo.

## Game-side components (build list)

1. **Modifier system** — data-driven registry of modifiers; a per-`Object` modifier set; hooks into existing behavior scripts (speed, aggression, damage, health, spawn) via `src/game/behaviors/` and `actors/`.
2. **Enemy registry / state extractor** — on-screen enemies → compact text (id, type, pos, active modifiers, remaining time).
3. **Possession + command queue** — override flag on `struct Object`; short command interpreter that triggers the enemy's behavior actions from its move inventory.
4. **Damage hook** — credit coins in `src/game/interaction.c` + fall-damage path.
5. **Economy manager** — pool, income, costs, spend validation, caps.
6. **Spawner** — `spawn_object.c`-based enemy/hurdle spawn at legal positions with whitelists.
7. **Hurdle/trap deployer** — static obstacles (chain chomp, spike trap, breakable wall).
8. **Neuro bridge** — websocket client (per `00-foundation.md` decision), action registry with schemas + validation, `action/result` handling, state pushes on cadence + events.
9. **Turn pacing + fallback** — one decision in flight, timeout handling, safe defaults.

## Suggested build order (execute later)

1. Modifier system on 2–3 enemies (goomba, koopa, bullet bill) + de-arming on kill.
2. Damage hook + economy + HUD display.
3. State text + bridge to Randy (`get_status`, `add_modifier`, `remove_modifier`).
4. Spawns + hurdles.
5. Possession + command queue (the most complex piece — do last).
6. Balance pass with Randy-driven stress, then live Neuro.

## Open questions / decisions

- [ ] Final economy numbers + modifier costs/durations (tune in playtest).
- [ ] Whittle the initial enemy set: recommend goomba, koopa, bullet bill, boo, thwomp, snufit.
- [ ] Hurdle types in V1 scope.
- [ ] Cap on simultaneous modifiers; stack cap per enemy.
- [ ] Should `spawn_enemy`/`spawn_hurdle` require line-of-sight / be near Mario, or anywhere on the level?
- [ ] Possession: is 30s override + command queue enough, or do we later allow longer/stronger for more coins?

## Exit criteria for V1

- Randy can: read state → add a modifier → see Mario take damage → earn coins → spawn an enemy/hurdle → possess an enemy and command it — all end-to-end, validated, with correct economy math.
- State text stays under ~1 screen of reading.
- A human (or debug AI) can still beat the level with max modifiers stacked.

## V2 note (parked, not forgotten)

V2 (Neuro/Evil driving Mario) is acknowledged as the harder problem: real-time platforming vs. turn-based input. `02-player-control.md` stays DRAFT; revisit only after V1 is proven. Ideas to revisit then: "intent" actions (move_to/jump/attack) + a local low-level executor, camera authority, and which twin drives.
