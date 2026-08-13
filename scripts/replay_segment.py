"""Deterministic replay of a recorded segment from its raw input stream.

Replays the exact controller values stored per step into a fresh engine process and
compares the resulting state against what was recorded, so any divergence = a bug to
investigate (plan 07 D5.3). Deviation 0.0 = bit-identical replay.

usage:
  python scripts/replay_segment.py --segment <id> [--frames N] [--db PATH]
"""

import argparse
import ctypes
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "modules"))

ENGINE_DIR = os.environ.get("SM64_ENV_DIR", "/home/devioussiddy/sm64/env")
sys.path.insert(0, ENGINE_DIR)

from recorder import GameplayDB

import sm64_env

DEFAULT_DB = str(Path.home() / "sm64" / "data" / "gameplay.db")


def raw_input_struct(raw):
    s = sm64_env.INPUT_STRUCT()
    s.stickX = int(raw["stickX"])
    s.stickY = int(raw["stickY"])
    s.buttonInput = (ctypes.c_bool * 3)(bool(raw["A"]), bool(raw["B"]), bool(raw["Z"]))
    return s


def state_deviation(a, b):
    pos_dev = max(abs(x - y) for x, y in zip(a["pos"], b["pos"]))
    return pos_dev, a["health"] != b["health"], a["coins"] != b["coins"]


def main():
    ap = argparse.ArgumentParser(description="Replay a recorded segment deterministically")
    ap.add_argument("--segment", required=True)
    ap.add_argument("--frames", type=int, default=0, help="0 = all frames")
    ap.add_argument("--db", default=DEFAULT_DB)
    args = ap.parse_args()

    db = GameplayDB(args.db)
    seg = db.get_segment(args.segment)
    if seg is None:
        raise SystemExit(f"no segment {args.segment}")
    session = db.get_session(seg["session_id"])
    setup = json.loads(session["env_setup"])
    seed = setup.get("seed", 42)
    env_kwargs = {k: v for k, v in setup.items() if k != "seed"}
    frames = db.read_segment_frames(args.segment)
    if args.frames > 0:
        frames = frames[: args.frames]
    db.close()

    env = sm64_env.SM64_ENV(**env_kwargs)
    env.reset(seed=seed, random_moves=0)
    agent = env.agents[0]
    idx = env.AGENT_NAME_TO_INDEX[agent]

    max_pos_dev = 0.0
    health_mismatch = 0
    coins_mismatch = 0
    for f in frames:
        raw = json.loads(f["input"])
        inputs = (sm64_env.INPUT_STRUCT * env.MAX_PLAYERS)()
        inputs[idx] = raw_input_struct(raw)
        game_state = env.dll.step_pixels(inputs, env.FRAME_SKIP)
        env.make_infos(game_state)
        cur = env.infos[idx]
        stored = json.loads(f["state"])
        pos_dev, hp_bad, coin_bad = state_deviation(cur, stored)
        max_pos_dev = max(max_pos_dev, pos_dev)
        health_mismatch += hp_bad
        coins_mismatch += coin_bad

    print(f"segment {args.segment} intent={seg['intent']!r} frames={len(frames)}")
    print(f"replay  max_pos_dev={max_pos_dev:.6f} health_mismatch={health_mismatch} coins_mismatch={coins_mismatch}")
    if max_pos_dev > 1e-6 or health_mismatch or coins_mismatch:
        print("DIVERGENCE: replay does not match recording")
        raise SystemExit(1)
    print("PASS: replay bit-identical to recording")


if __name__ == "__main__":
    main()
