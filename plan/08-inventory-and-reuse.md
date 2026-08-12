# Plan 08 — Inventory & Reuse Research

**Status: COMPLETE (research done 2026-08-12).**

This plan inventories what we have, what we need, and — critically — what already
exists that we can reuse rather than build. It sharpens the Phase 0 port-base
decision and the Phase 4 balance-sim harness decision.

---

## Part 1 — Inventory

### A. Things we HAVE

| Item | Where | Notes |
|---|---|---|
| SM64 decomp source | `C:\evil_vs_neuro_64\evil-vs-neuro-64` | behaviors/actors as C, not ROM. All V1 enemy data lives here. |
| SM64 tools/notes | same repo: `tools/`, notes | decomp tooling, scripts |
| Neuro SDK repo (docs + examples + Randy) | `C:\evil_vs_neuro_64\neuro-sdk` | `API/SPECIFICATION.md`, example integrations, **Randy test bot** (functional reference) |
| Rig | this PC | i5-10400, 64GB RAM, RTX 3060 12GB, WSL2 (Ubuntu) installed, ~1TB free |
| Ollama | rig, running | mistral, qwen3-coder:30b, gemma3:12b — serves fake-Neuro + label-assist |
| TheBarracks | Debian 13 @ 192.168.100.60 | Docker 29 + Portainer + restic backups, always-on |
| RL knowledge + tools | — | PyTorch, CleanRL, sklearn, SQLite — all installable on rig |
| Plans 00–07 | `plan/` | architecture, V1/V2 design, data & AI tracks, Phase 0 |

### B. Things we NEED (capability — not yet sourced)

| Capability | Reuse? | Source candidate |
|---|---|---|
| Run SM64 natively, deterministically, many instances | **reuse** | see Part 2 Tier 1 (#1) |
| State extraction (position, velocity, health, flags, coins) | **reuse** | Gumbo64/sm64-AI provides it |
| Input injection per frame (not controller-emulation) | **reuse** | same |
| Multi-instance + load-into-level + reset | **reuse** | same (matches Plan 04 sim harness) |
| Neuro bridge (websocket, messages, commands, actions) | **reuse** | libneurosdk (C) / C++ websocketpp SDK |
| Fake Neuro for sims + full-pipeline testing | **reuse** | Randy (deterministic), Gary/Jippity (LLM-ish), or Ollama direct |
| Train an RL policy (Mario skill) | **reuse** | CleanRL + existing SM64 env examples |
| RAM/struct docs (validate state fields) | **reuse** | STROOP, SM64LuaRedux, DataCrystal |
| LLM-driven play proof | **reference** | metamysteries8/sm64ai |

### C. Things we MUST CREATE (no off-the-shelf equivalent)

1. **Bridge module** (sits between game and Neuro; own game protocol logic).
2. **Determinism layer** (fixed-timestep, seeded RNG, frame-accurate input log/replay).
3. **Intent grammar** + capture/classify tooling (how WE label a frame/segment as intent).
4. **Canonical state schema** + serializers (shared by game, bridge, DB, sims).
5. **Condition-fingerprint cells** + segment DB schema (Plan 06: the replay library).
6. **Context generator** (store-informed; templates + LLM, numbers grounded in data).
7. **Telemetry event stream + structured logging** (ground truth for everything).
8. **KPI grader** (goal/speed/inputs from logs).
9. **V1 modifier system, possession, coin economy** (game C code — no existing equivalent).
10. **Balance sim harness** if we don't reuse sm64-AI's env API (or a thin wrapper over it).

---

## Part 2 — Research findings: reuse candidates

### Tier 1 — near-certain reuse

#### 1. Gumbo64/sm64-AI — sm64ex-coop + Python AI interface ⭐ biggest find
- Fork of **sm64ex-coop** (which itself descends from sm64ex/sm64-port) adding a Python AI interface.
- **Native C execution — no emulator.** Same engine as our source, but runnable.
- Python env API exposes: **images + numerical features (position, velocity, height, health)**,
  load into any level directly, **multiple concurrent instances**, reset.
- Ships **CleanRL/PyTorch examples** and **PettingZoo API**; pretrained models on HuggingFace.
- Implication: the "state extraction + training interface + multi-instance + level load"
  block of Phase 0 already exists. We should **prototype on this** before writing our own
  C bridge into sm64ex.

#### 2. Port base family (for the target build)
- `sm64pc/sm64ex` — feature-dense single-player fork of sm64-port (1.8k stars; options menu,
  external packs, enhancements).
- `sm64ex-coop` / `sm64coopdx` — multiplayer, but adds a **Lua API** for scripting
  (state read + input control without recompiling C) → the base of Gumbo64/sm64-AI.
- Gumbo64/sm64-AI already wraps the coop line with Python, so Tier-1 #1 likely supersedes
  hand-rolling on sm64ex. Fallback remains sm64ex + custom C bridge.

#### 3. Neuro bridge transport
- **libneurosdk (C)** or **neuro-sdk-websocketpp (C++)** — community C/C++ SDKs
  implementing the Neuro websocket protocol (from neuro-sdk README). Reuse instead of
  writing our own ws client. The protocol itself is small (JSON over websocket) — fallback
  is a hand-rolled client if the SDKs prove awkward.

#### 4. Fake Neuro
- **Randy** (in-repo, functional), **Gary** (Ollama backend), **Jippity** (token-based mock),
  or our own Ollama models. Deterministic Randy for sims; Ollama-driven for realistic tests.

#### 5. Tooling & infra
- `record_demo` enhancement (from decomp, already in our repo) for input recording.
- Ollama (label-assist, fake Neuro), SQLite, restic, Docker/Portainer (TheBarracks),
  MLflow/MinIO if/when we add them.

### Tier 2 — strong reference / partial reuse

- **Retro-ML** (Tourmi) — NEAT-based parallel SM64 training on emulator. Architecture
  reference for multi-instance harnesses (how to run N games and distribute work).
- **STROOP** (SM64-TAS-ABC) — SM64 RAM map / struct documentation. Validates which memory
  offsets hold what; same structs live in the PC port.
- **SM64LuaRedux / Mupen64-RR** — TAS scripting: savestates, input brute-force, frame
  stepping. Reference for determinism/replay concepts; emulator-only so not a base.
- **MikeXander/SM64Scripts** — routing/RNG brute-force. Reference for deterministic search.

### Tier 3 — validate our approach (not reusable directly)

- **metamysteries8/sm64ai** — web-based LLM-in-the-loop SM64 player. Proves LLM-direct-play
  is possible; our design (LLM as commander, trained policy as hands) is the disciplined
  version of this. Good sanity check that the AI-in-the-loop concept works for SM64.
- **PyTorch Mario RL tutorial / gym-super-mario-bros** — NES Mario, but standard DQN/PPO
  starter patterns via CleanRL; relevant for the skill-policy track.

---

## Part 3 — Existing SM64 AI players & models (research 2026-08-12)

Answer to "are there existing AI models for playing SM64?" — yes, several, and one set is
directly reusable because it trains inside our chosen base.

- **Gumbo64/sm64-AI `trained_models/` (coop branch) — directly reusable.** The repo ships
  pretrained curiosity-LSTM models for BOB and BITDW (the paths referenced by
  `sm64_env_cleanrl_curiosity.py`). These are SM64 policies that train inside the exact base
  we adopt. Also on HF as `Gumbo64/sm64-curiosity-img`. → warm-start candidates for Plan 05.
- **hugo74130/sm64 (HuggingFace, Jul 2026)** — a **Qwen3 LoRA fine-tuned on SM64 speedrun /
  TAS reasoning** (conversational LLM that knows SM64 routing/strategy). cc-by-nc-4.0 (non-
  commercial). → LLM knowledge source for the context generator / Neuro assistant; possible
  seed for a Neuro-flavored fine-tune. License caveat noted.
- **Beyond The Rainbow (VIPTankz/BTR, ICML 2025)** — MIT. Rainbow DQN + 6 extensions,
  desktop-PC-trainable, applied to 3D games on Dolphin (SMG/MK/SSBM); a Jan-2026 video
  ("AI Learns to DESTROY SM64") applied it to SM64 slide levels. → algorithm + hyperparameter
  reference for our skill-policy track (vectorized parallel envs; BTR hyperparams transfer).
  They use emulator+savestate resets; our port resets deterministically instead.
- **metamysteries8/sm64-ai-player** (web, LLM-in-the-loop) — design reference. Features:
  AI Play (LLM), RL Play, **LRL** (lightweight TAS-trained net priming RL ≈ behavioral
  cloning warm start), Deep Trainer (WebGPU online learning), **Pre-Plan mode** (multi-step
  mini-TAS commands per turn ≈ our command design). Reality check from the author:
  "current AI models absolutely SUCK at playing Mario."
- **Alexander-Xaiver/sm64-nvidia** — old ML motion-control project (move/jump/attack/
  crouch/menus via object detection). Low relevance.
- **yumouwei/super-mario-bros-reinforcement-learning** — NES SMB, SB3 PPO, GPL-3.0,
  pretrained World-1-1 model. NES-only; starter-pattern reference.
- **No public SM64 screen+input dataset exists** (Dere-Wah confirmed). Our intent-tagged
  replay DB (Plans 04/05) is original work, not a re-download.

Implications:
1. Plan 05 has three warm-start options, in order of fit: (a) Gumbo64's own BOB/BITDW
   curiosity models (same base, zero porting), (b) BTR-style value-based method + its
   hyperparameters (3D-capable, desktop-trainable), (c) metamysteries8's LRL idea
   (TAS→behavioral-cloning warm start), which aligns with our TAS/TAS curriculum concept.
2. hugo74130/sm64 could inform the context generator's strategy knowledge today (before any
   training) — a known-good SM64 LLM, caveat cc-by-nc.
3. No SM64 dataset to fetch → data collection remains our own pipeline (Plans 04/06).

---

## Part 4 — Implications & recommendations

1. **Port-base decision: RESOLVED 2026-08-12.** `Gumbo64/sm64-AI` is the **CHOSEN Phase 0 base**
   — build + smoke + determinism spike passed (see plan 09). It already solves state
   extraction, input, multi-instance, level loading, and RL envs. Fallback to
   sm64ex + custom C bridge only if the co-op divergence or Python coupling later proves
   limiting.
2. **Balance sims (Plan 04) reuse the same env API** — multi-instance + load-into-level +
   reset maps directly onto the sim harness. Do not build a separate harness.
3. **The genuinely new engineering** is the context flow: canonical schema, intent capture,
   segment DB, context generator, telemetry, KPI grader. That's where our effort goes.
4. **Bridge is small** if we reuse a Neuro SDK transport and only write the game-protocol layer.

---

## Part 5 — Open decisions

- [x] Port base for Phase 0: **CHOSEN — Gumbo64/sm64-AI** (spike passed 2026-08-12, see plan 09)
- [ ] Neuro transport: libneurosdk (C) vs C++ SDK vs hand-rolled ws client?
- [ ] Fake Neuro default: Randy (deterministic) vs Ollama-driven (realistic)?
- [ ] Confirm V1 enemy data can be reconstructed in the port from our decomp source (task for Phase 0 spike).
