"""Unit check for the context generator — pure python, no engine."""

import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "modules"))

from recorder.db import GameplayDB
from context.generator import build_facts, query_history, render, label_interact


def check(label, cond):
    print(("PASS" if cond else "FAIL") + "  " + label)
    return cond


ok = True

tmp = tempfile.mkdtemp()
db = GameplayDB(Path(tmp) / "g.db")
sid = db.create_session(engine_commit="x")

fp = {"cell_id": "cellA", "canonical": {}}
s1 = db.begin_segment(sid, "move_to(star)", 0, fp)
db.end_segment(s1, 10, success=0)
s2 = db.begin_segment(sid, "move_to(star)", 0, fp)
db.end_segment(s2, 10, success=0)
s3 = db.begin_segment(sid, "jump_on(goomba_1)", 0, fp)
db.end_segment(s3, 20, success=1)

hist = query_history(db, "cellA")
ok &= check("history counts", hist["move_to(star)"] == {"n": 2, "success": 0} and hist["jump_on(goomba_1)"] == {"n": 1, "success": 1})
ok &= check("history excludes unclassified cell", query_history(db, "cellB") == {})

state = {
    "pos": [100.0, 50.0, 200.0],
    "health": 8,
    "coins": 3,
    "action": 0x04000440,
    "heightAboveGround": 10.0,
    "level": {"levelNum": 4, "areaIndex": 1, "actNum": 0},
    "enemies": [
        {"pos": [102.0, 50.0, 200.0], "behavior": "0x1234", "interactType": 1 << 15},
        {"pos": [5000.0, 50.0, 5000.0], "behavior": "0x5678", "interactType": 1 << 3},
    ],
}
facts = build_facts(state, objective="jump_on(goomba_1)")
ok &= check("facts mario", facts["mario"]["action"] == "walking" and facts["mario"]["coins"] == 3 and facts["mario"]["grounded"])
ok &= check("threat labels + sort", facts["threats"][0]["type"] == "stompable" and facts["threats"][0]["far"] is False and facts["threats"][1]["type"] == "damage" and facts["threats"][1]["far"] is True)
ok &= check("label_interact fallback", label_interact(0) == "0x0")

hero = render(facts, hist, role="hero")
ok &= check("render objective+history+recommend",
            "OBJECTIVE jump_on(goomba_1)" in hero
            and "move_to(star): 0/2 success" in hero
            and "jump_on(goomba_1): 1/1 success" in hero
            and "RECOMMEND jump_on(goomba_1)" in hero)
enemy = render(facts, {}, role="enemy")
ok &= check("render empty history + economy",
            "no classified segments" in enemy and "per-role coin pools stay separate" in enemy)

db.close()
print("OVERALL:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
