"""CLI: capture an intent-tagged segment into the gameplay DB.

usage:
  python scripts/record_segment.py --intent "jump_on(goomba_1)" \
      --frames 120 --actions "0,1" --success 1 --notes "smoke"

Runs against the engine env in WSL (SM64_ENV_DIR, default ~/sm64/env).
"""

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "modules"))

ENGINE_DIR = os.environ.get("SM64_ENV_DIR", "/home/devioussiddy/sm64/env")
sys.path.insert(0, ENGINE_DIR)

from recorder import GameplayDB, Recorder
from log import setup_logging

DEFAULT_DB = str(Path.home() / "sm64" / "data" / "gameplay.db")
DEFAULT_LOG_DIR = str(Path.home() / "sm64" / "data" / "logs")


def read_engine_commit():
    p = REPO_ROOT / "engine-commit.txt"
    if not p.exists():
        return None
    return p.read_text().strip().splitlines()[0].strip()


def main():
    ap = argparse.ArgumentParser(description="Record an intent-tagged gameplay segment")
    ap.add_argument("--intent", required=True, help="e.g. jump_on(goomba_1)")
    ap.add_argument("--frames", type=int, default=60, help="env steps to record")
    ap.add_argument("--seed", type=int, default=42, help="RNG seed (deterministic runs)")
    ap.add_argument("--actions", default="0,1", help="comma-separated ACTION_BOOK indices to cycle")
    ap.add_argument("--success", type=int, choices=[0, 1], default=None, help="classify intent result")
    ap.add_argument("--notes", default=None, help="classify/label notes")
    ap.add_argument("--db", default=DEFAULT_DB, help="SQLite path")
    ap.add_argument("--log-dir", default=DEFAULT_LOG_DIR, help="JSON-lines log directory")
    ap.add_argument("--frame-skip", type=int, default=4)
    ap.add_argument("--img", type=int, default=128)
    args = ap.parse_args()

    action_cycle = [int(x) for x in args.actions.split(",")]
    engine_commit = read_engine_commit()

    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = GameplayDB(db_path)

    env_setup = {
        "MAX_PLAYERS": 1,
        "IMG_WIDTH": args.img,
        "IMG_HEIGHT": args.img,
        "N_RENDER_COLUMNS": 1,
        "FRAME_SKIP": args.frame_skip,
        "seed": args.seed,
    }
    session_id = db.create_session(engine_commit=engine_commit, env_setup=env_setup, note="cli record")
    log = setup_logging(args.log_dir, session_id)
    log.info("session_start", extra={"session_id": session_id, "engine_commit": engine_commit})

    import sm64_env

    env = sm64_env.SM64_ENV(
        MAX_PLAYERS=1,
        IMG_WIDTH=args.img,
        IMG_HEIGHT=args.img,
        N_RENDER_COLUMNS=1,
        FRAME_SKIP=args.frame_skip,
    )
    env.reset(seed=args.seed, random_moves=0)
    agent = env.agents[0]

    rec = Recorder(env, db, session_id, agent, logger=log)
    try:
        seg_id = rec.begin_segment(intent=args.intent)
        print(f"segment {seg_id} | intent={args.intent!r} | session {session_id}")
        print(f"engine {engine_commit} | cell {db.get_segment(seg_id)['condition_cell_id'][:12]}...")

        for i in range(args.frames):
            a = action_cycle[i % len(action_cycle)]
            rec.step({agent: a})

        done = rec.end_segment(success=args.success, notes=args.notes)
    except BaseException as exc:
        dump = rec.failure_dump(notes=f"crash:{type(exc).__name__}")
        log.error(
            "failure_capture",
            extra={"session_id": session_id, "segment_id": rec.segment_id, "dump": dump, "msg": str(exc)},
        )
        print(f"FAILED: {type(exc).__name__}: {exc}")
        print(f"last-frames dumped to {dump}")
        db.close()
        raise
    seg = db.get_segment(done)
    print(f"done  segment={done} frames={seg['frame_count']} game_frames={seg['start_game_frame']}..{seg['end_game_frame']}")
    print(f"      success={seg['intent_success']} cell={seg['condition_cell_id']}")
    print("first frame raw input/state sample:")
    for f in db.sample_frames(done, limit=1):
        print(f"  game_frame={f['game_frame']} action={f['action_index']} input={f['input']}")
        s = json.loads(f["state"])
        print(f"  pos={s['pos']} health={s['health']} coins={s['coins']} action={hex(s['action'])} enemies={len(s['enemies'])}")

    print(f"db   {db_path} | segments={db.count_segments()} frames={db.count_frames()} cells={len(db.condition_cells())}")
    db.close()


if __name__ == "__main__":
    main()
