"""Unit check for Telemetry.diff — pure python, no engine needed."""

import json
import sqlite3
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "modules"))

from recorder.db import GameplayDB
from recorder.telemetry import Telemetry


def state(health=8, coins=0, died=False):
    return {"health": health, "coins": coins, "died": died}


def check(label, cond):
    print(("PASS" if cond else "FAIL") + "  " + label)
    return cond


ok = True
t = Telemetry(db=None)

ok &= check("hp drop -> damage_taken", t.diff(state(8), state(6)) == [("damage_taken", {"amount": 2})])
ok &= check("coin gain -> coin_gained", t.diff(state(8, 0), state(8, 3)) == [("coin_gained", {"amount": 3})])
ok &= check("no change -> none", t.diff(state(8, 5), state(8, 5)) == [])
ok &= check("hp drop + coin gain combined",
            t.diff(state(8, 0), state(6, 2)) == [("damage_taken", {"amount": 2}), ("coin_gained", {"amount": 2})])
ok &= check("death edge", t.diff(state(1), state(0)) == [("damage_taken", {"amount": 1}), ("death", {"health": 0})])
ok &= check("spawn after death", t.diff(state(0), state(8)) == [("spawn", {})])
ok &= check("no double death", t.diff(state(0), state(0)) == [])

tmp = tempfile.mkdtemp()
db = GameplayDB(Path(tmp) / "t.db")
db.write_event("sess", "seg", "mario_0", 42, "damage_taken", {"amount": 1})
db.write_event("sess", "seg", "mario_0", 43, "coin_gained", {"amount": 5})
ev = db.get_events(segment_id="seg")
ok &= check("events written + read", len(ev) == 2 and ev[0]["event_type"] == "damage_taken")
ok &= check("payload roundtrip", json.loads(ev[1]["payload"])["amount"] == 5)
ok &= check("schema version migrated", db.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()["value"] == "2")
db.close()

print("OVERALL:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
