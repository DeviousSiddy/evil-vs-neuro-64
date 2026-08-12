# Plan 06 — Infrastructure: Where Things Run (TheBarracks vs Dual-Boot CachyOS)

**Status: RECOMMENDATION MADE — decide below. Nothing implemented.**

## The question

Set up compute for the AI/data work using:
- **TheBarracks** — Debian 13 Docker box (4 cores, 7.6 GiB RAM, no GPU, restic backups, always-on, LAN `192.168.100.60`), and/or
- **Dual-boot CachyOS** on this rig (RTX 3060 12GB, i5-10400, 64GB RAM, ~1TB free).

## Machine facts (measured 2026-08-12)

| | Rig (this PC) | TheBarracks |
|---|---|---|
| OS | Windows 11 + WSL2 (Ubuntu installed) | Debian 13 |
| CPU | i5-10400 (6c) | 4 cores |
| RAM | **64 GB** | 7.6 GB |
| GPU | **RTX 3060 12 GB** | none |
| Docker | not installed | Docker 29 + Portainer + restic backups |
| LLM | ollama running (mistral, qwen3-coder:30b, gemma3:12b) | — |
| Uptime | interactive workstation | always-on server |

## Recommendation: split roles, NO dual-boot (yet)

Use each machine for what it's good at. Do not add CachyOS until we hit a concrete wall.

```
RIG (interactive, GPU)                    TheBarracks (batch + storage, always-on)
├─ Game + recorder          │             ├─ Headless balance sims (Plan 04) in Docker
│   (SM64 PC port, WSL2)    │             │   (SM64 is light — CPU fine, runs 24/7)
├─ Training (PyTorch+CUDA)  │  LAN/sync   ├─ DB + artifact server (SQLite/Postgres, MLflow,
│   (12GB VRAM is plenty)   ──────────▶  │    MinIO) for gameplay DB + models + eval logs
├─ Ollama (fake-Neuro stub, │             ├─ Randy / Gary test bots (neuro-sdk)
│   auto-label assist)      │             └─ restic → OneDrive = automatic backups
└─ Bridge + low-level ctrl  │                 of DB/artifacts
```

### Why this split

- **Recording is interactive** — a human plays. It must run on the rig with a real display/GPU.
- **Training wants GPU** — 12GB VRAM on the rig is ample for our small models; TheBarracks (no GPU) would make training miserable.
- **Sims are batch** — TheBarracks is already an always-on Docker box; headless SM64 sims (`04`) fit it perfectly and free the rig.
- **Storage/backups** — TheBarracks already does restic → OneDrive; put DB/artifacts there so they're backed up automatically.
- **Ollama stays on the rig** — it's already running; the fake-Neuro stub and label-assist talk to it over localhost/LAN.

### Why not dual-boot (yet)

- WSL2 Ubuntu is **already installed** and covers the Linux needs: building/running the SM64 PC port (WSLg), PyTorch with CUDA, dev tooling.
- All components work on Windows+WSL2; dual-boot only adds reboot friction to an already iterative workflow.
- **Keep CachyOS as Plan B** — switch if we hit: WSLg rendering problems with the game, CUDA-in-WSL flakiness, or if native Linux recording perf matters.

### Windows/WSL2 specifics

- No Docker needed on the rig — training uses a plain venv/conda in WSL2 (requirements.txt pinning = reproducibility for now). Docker stays a TheBarracks thing.
- Localhost forwarding WSL2 ↔ Windows is built in: game in WSL2 can reach ollama (Windows) and TheBarracks over the LAN directly.
- WSL2 Ubuntu is currently stopped; it gets enabled when we start the game build.

## What we'd set up on each machine

### Rig (Windows + WSL2)
1. SM64 PC port build/run inside WSL2 Ubuntu (WSLg window for recording).
2. Python ML env in WSL2: PyTorch (CUDA), sklearn, pandas, sqlite3. (venv, not Docker.)
3. Recorder/bridge that emits segments; syncs batches to TheBarracks.
4. Ollama stays as-is (Windows native).

### TheBarracks (Docker)
1. DB service (SQLite file-mounted, or Postgres if it grows) for gameplay DB + eval results.
2. Artifact store (MLflow and/or a MinIO bucket) for models + logs. Keep minimal — don't over-engineer at the start.
3. Randy (neuro-sdk) container for remote test bot.
4. Balance-sim container (Plan 04 harness) — headless runs, CPU.
5. restic already covers the box — ensure DB/artifact paths are in its backup list.

## Data flow (one direction, batched)

`Rig records/trains → push segment batches + model artifacts → TheBarracks stores + backs up → TheBarracks runs sims → results back to the DB → rig pulls for training`

## Open questions / decisions

- [ ] Accept the split (rig = interactive/GPU, TheBarracks = batch/storage), no dual-boot yet?
- [ ] TheBarracks storage: SQLite on a volume vs Postgres container from day one? (Proposal: SQLite, Postgres only if concurrent writers appear.)
- [ ] Do we enable WSL2 Ubuntu now to build/run the game, or keep planning until V1 foundation is decided (`00-foundation.md`)?
- [ ] Budget: VRAM is shared between ollama (currently ~4.7GB) and training. Fine at our scale, but note it if we train while ollama serves.
