"""Demo the context generator against recorded data (plan 07 D6).

Uses a stored segment's frame as "live state" and its condition cell to query the
store history, then renders the decision text a twin would read.

usage:
  python scripts/context_demo.py --segment <id> [--frame 0] [--role hero|enemy]
"""

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "modules"))

from recorder import GameplayDB
from context.generator import build_facts, query_history, render, polish

DEFAULT_DB = str(Path.home() / "sm64" / "data" / "gameplay.db")


def main():
    ap = argparse.ArgumentParser(description="Render sample context from a recorded segment")
    ap.add_argument("--segment", required=True)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--role", default="hero", choices=["hero", "enemy"])
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--ollama", action="store_true", help="apply grounded LLM polish (stub)")
    args = ap.parse_args()

    db = GameplayDB(args.db)
    seg = db.get_segment(args.segment)
    if seg is None:
        raise SystemExit(f"no segment {args.segment}")
    frames = db.read_segment_frames(args.segment)
    history = query_history(db, seg["condition_cell_id"])
    db.close()
    if args.frame >= len(frames):
        raise SystemExit(f"segment has {len(frames)} frames; --frame {args.frame} out of range")

    state = json.loads(frames[args.frame]["state"])
    facts = build_facts(state, objective=seg["intent"])
    text = render(facts, history, role=args.role)
    if args.ollama:
        text = polish(text, facts)

    print(f"cell={seg['condition_cell_id']} frame={args.frame} of {len(frames)}")
    print("---- context ----")
    print(text)


if __name__ == "__main__":
    main()
