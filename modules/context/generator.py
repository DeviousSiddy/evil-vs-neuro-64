"""Context generator (plan 07 D6): facts from live state + store history → decision text.

Rules-based first (deterministic, cheap); Ollama-assisted polish is the grounded
upgrade path — the LLM may reword, never invent numbers. The rules output IS the
Phase 0 deliverable.
"""

import math

INTERACT_LABELS = {
    1 << 3: "damage",
    1 << 6: "pole",
    1 << 7: "koopa",
    1 << 9: "breakable",
    1 << 15: "stompable",
    1 << 19: "koopa_shell",
    1 << 22: "hit_from_below",
    1 << 23: "text",
}

ACTION_NAMES = {
    0x0C400201: "idle",
    0x04000440: "walking",
    0x03000880: "jump",
    0x008008A9: "ground_pound",
    0x018008AC: "jump_kick",
    0x0188088A: "dive",
    0x04000470: "jump_land",
    0x0C000230: "jump_land_stop",
    0x00000442: "hold_walking",
}

DEFAULT_INTENTS = [
    "move_to(star)",
    "jump_on(<enemy>)",
    "collect(coin)",
    "attack(<enemy>)",
    "avoid(<enemy>)",
    "ground_pound_on(<enemy>)",
    "wait(2s)",
]


def label_interact(interact_type):
    for mask, label in sorted(INTERACT_LABELS.items(), reverse=True):
        if interact_type & mask:
            return label
    return f"0x{interact_type:x}"


def action_name(action):
    return ACTION_NAMES.get(action, hex(action))


def build_facts(state, objective=None):
    pos = state["pos"]
    threats = []
    for e in state["enemies"]:
        dist = math.dist(pos, e["pos"])
        threats.append(
            {
                "dist": round(dist, 1),
                "type": label_interact(e["interactType"]),
                "behavior": e["behavior"],
            }
        )
    threats.sort(key=lambda t: t["dist"])
    for t in threats:
        t["far"] = t["dist"] > 1500.0
    return {
        "mario": {
            "pos": tuple(round(v, 1) for v in pos),
            "health": state["health"],
            "coins": state["coins"],
            "action": action_name(state["action"]),
            "grounded": state["heightAboveGround"] < 50,
            "heightAboveGround": round(state["heightAboveGround"], 1),
        },
        "level": state["level"],
        "threats": threats[:3],
        "economy": {"separate": True, "pool": "per-role"},
        "actions": DEFAULT_INTENTS,
        "objective": objective,
    }


def query_history(db, cell_id):
    stats = {}
    rows = db.conn.execute(
        "SELECT intent, intent_success FROM segments WHERE condition_cell_id = ? AND intent_success IS NOT NULL",
        (cell_id,),
    ).fetchall()
    for row in rows:
        entry = stats.setdefault(row["intent"], {"n": 0, "success": 0})
        entry["n"] += 1
        entry["success"] += row["intent_success"]
    return stats


def render(facts, history, role="hero"):
    lines = [f"=== {role.upper()} context ==="]
    m = facts["mario"]
    lines.append(
        f"MARIO hp {m['health']}/8 coins {m['coins']} pos {m['pos']} "
        f"{m['action']} {'grounded' if m['grounded'] else 'airborne'}"
    )
    if facts["objective"]:
        lines.append(f"OBJECTIVE {facts['objective']}")
    if facts["threats"]:
        lines.append("THREATS (nearest first)")
        for t in facts["threats"]:
            tag = "far" if t["far"] else ""
            lines.append(f"  {t['type']} @ {t['dist']}m {tag}")
    else:
        lines.append("THREATS none")
    if history:
        total = sum(v["n"] for v in history.values())
        lines.append(f"HISTORY (this condition cell, n={total})")
        for intent, st in sorted(history.items()):
            lines.append(f"  {intent}: {st['success']}/{st['n']} success")
        if role == "hero":
            best = max(history.items(), key=lambda kv: kv[1]["success"] / kv[1]["n"])
            lines.append(
                f"RECOMMEND {best[0]} ({best[1]['success']}/{best[1]['n']} in this cell)"
            )
    else:
        lines.append("HISTORY (this condition): no classified segments yet")
    lines.append("AVAILABLE ACTIONS")
    for a in facts["actions"]:
        lines.append(f"  {a}")
    if role == "enemy":
        lines.append("ECONOMY (V1): per-role coin pools stay separate; spend advice pending")
    return "\n".join(lines)


def polish(text, facts, model=None):
    """Ollama-assisted reword hook (grounded: numbers must come from facts).
    Phase 0 deliverable is the rules-based text, so this returns it unchanged."""
    return text
