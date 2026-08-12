# Plan 02 — V2: Neuro (or Evil) Controls the Main Character

**Status: DRAFT — needs decision (see `00-foundation.md` first). Nothing implemented.**

## Concept

The AI twin takes the **player's** role: she steers Mario and tries to finish the game (collect stars/coins, complete levels). The game is real-time, so we must build a **control system** that lets her act through the character without requiring her to do 60fps input.

## The control system (brain + hands, again)

```
Neuro (brain)                     Local controller (hands)
"Go to the star"      ────────▶   pathfind + move toward target
"Jump the gap"        ────────▶   jump input at the right moment
"Wait for Goomba"     ────────▶   hold position, track enemy timing
"Ground pound"        ────────▶   press B down + hold A at apex
```

The **low-level controller** is the new component. It interprets a small set of **intents** (go to, jump, attack, wait, activate, etc.) into real button presses on `gPlayer1Controller` (`src/game/mario.c` / controller structs). It needs awareness of:
- Mario's action state (which `mario_actions_*.c` state he's in) to know what's possible,
- nearby geometry/enemies (surface/object data),
- timing (e.g. jump early vs. at ledge).

This is the hardest technical piece. It is essentially writing a simple platformer AI/bot and letting Neuro pick the intent.

## Registered actions (Neuro's menu)

Turn-flavored, discrete intents (schemas included):
- `move_to` — param: target name (from state text: star, coin, platform, warp)
- `jump` — param: direction/distance hint
- `attack` — param: enemy on screen
- `use_object` — param: which object (cannon, switch, block)
- `wait` — param: seconds
- `swim` / `climb` — context-specific when state demands it

## State text Neuro receives

Every 1–2s (and on important events): position, health, coins, current action state, goal location, on-screen enemies/objects, and a short "what can I do right now" hint. Keep it compact.

## Character management (V2 vs V3 overlap)

- The `startup` ack gives `characterId` (`neuro` vs `evil`). Decide which twin drives Mario:
  - Fixed (e.g. Neuro is the player).
  - Selectable per session (new-game choice).
  - In V3: routed per connection (see `03-versus-mode.md`).
- If we only ever connect one twin, keep it simple: the first connected character drives.

## Game-side components

1. **State extractor** — Mario position/health/coins/action state + nearby objects → text.
2. **Intent executor / low-level controller** — converts intents to `gPlayer1Controller` inputs; respects action state (`mario_actions_*.c`) and uses `gMarioState` fields.
3. **Goal tracker** — reads current level's star/objective (`src/game/level_update.c`, save/objective data) so state text can name the objective.
4. **Action registry + result handling** — Neuro actions above, with validation.
5. **Turn pacing + fallback** — if Neuro stalls or force-fails, do a safe default (stop input / resume idling), never leave an input held.
6. **Winning/success hook** — detect star collection / act clear to send success context.

## Open questions / decisions

- [ ] Which twin drives Mario by default (Neuro, Evil, selectable)?
- [ ] Scope of level completion: full 120-star run, a curated set of levels, or just one test level first?
- [ ] How autonomous should the low-level controller be? (Options: only execute explicit intents → vs. auto pathfind toward the star unless told otherwise.)
- [ ] What happens when Neuro's intent is impossible (no path)? Reply with failed result + hint, or fallback behavior?
- [ ] Do we let her "take over" the camera too, or keep camera automated?

## Exit criteria for V2

- Randy can: read Mario's state, issue `move_to` + `jump` + `attack`, and the game executes them successfully in a test level.
- A real game clear (even one star) achievable with the intent system under manual/scripted prompts before trying live Neuro.
