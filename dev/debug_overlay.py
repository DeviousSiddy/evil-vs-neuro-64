"""Dev-only ASCII overlay: replay a recorded segment from the DB as text.

Shows positions / action / health / coins / nearest enemy per frame plus a
context-preview line (a stand-in for the plan 07 D6 context generator).

usage:
  python dev/debug_overlay.py --segment <id> [--frames N]
"""

import argparse
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "modules"))

from recorder import GameplayDB
from context.generator import label_interact, action_name

DEFAULT_DB = str(Path.home() / "sm64" / "data" / "gameplay.db")


def input_label(raw):
    parts = []
    sx, sy = raw["stickX"], raw["stickY"]
    if sy > 40:
        parts.append("FWD")
    elif sy < -40:
        parts.append("BACK")
    if sx > 40:
        parts.append("RIGHT")
    elif sx < -40:
        parts.append("LEFT")
    for b, name in (("A", "A"), ("B", "B"), ("Z", "Z")):
        if raw[b]:
            parts.append(name)
    return "+".join(parts) if parts else "idle"


def nearest_enemy(state):
    best = None
    best_dist = float("inf")
    for e in state["enemies"]:
        d = math.dist(state["pos"], e["pos"])
        if d < best_dist:
            best, best_dist = e, d
    return best, best_dist


def context_preview(state, best, dist):
    threat = label_interact(best["interactType"]) if best else "none"
    pos = state["pos"]
    return (
        f"CONTEXT mario@{pos[0]:.0f},{pos[1]:.0f},{pos[2]:.0f} "
        f"hp={state['health']} coins={state['coins']} act={action_name(state['action'])} "
        f"threat={threat} nearest={dist:.1f}m modifiers=[]"
    )


def main():
    ap = argparse.ArgumentParser(description="ASCII overlay from a recorded segment")
    ap.add_argument("--segment", required=True)
    ap.add_argument("--frames", type=int, default=0, help="0 = all frames")
    ap.add_argument("--db", default=DEFAULT_DB)
    args = ap.parse_args()

    db = GameplayDB(args.db)
    seg = db.get_segment(args.segment)
    if seg is None:
        raise SystemExit(f"no segment {args.segment}")
    frames = db.read_segment_frames(args.segment)
    db.close()
    if args.frames > 0:
        frames = frames[: args.frames]

    print(f"segment {args.segment} intent={seg['intent']!r} cell={seg['condition_cell_id'][:12]}...")
    for f in frames:
        raw = json.loads(f["input"])
        state = json.loads(f["state"])
        best, dist = nearest_enemy(state)
        en = "nearest enemy dist=%.1f %s" % (dist, label_interact(best["interactType"])) if best else "no enemies"
        print(
            f"frame {f['frame_idx']:>4} gf {f['game_frame']:>4} [{input_label(raw):>10}] "
            f"pos=({state['pos'][0]:.1f},{state['pos'][1]:.1f},{state['pos'][2]:.1f}) "
            f"hp{state['health']} c{state['coins']} {action_name(state['action'])} | {en}"
        )
        print("  " + context_preview(state, best, dist))


if __name__ == "__main__":
    main()
