"""Condition fingerprinting (plan 05 1.3): compact vector tagging a segment start.

Canonical form is a sorted-key dict so equal conditions hash to the same cell.
"""

import hashlib
import json


def _distance(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


def compute_fingerprint(state):
    """state is the canonical per-agent state dict from sm64_env.infos."""
    mario_pos = state["pos"]
    enemies = state["enemies"]
    nearest = None
    if enemies:
        nearest = min(
            enemies,
            key=lambda e: _distance(mario_pos, e["pos"]),
        )
    canonical = {
        "level": state["level"],
        "mario": {
            "pos": [round(v, 2) for v in mario_pos],
            "health": state["health"],
            "action": state["action"],
            "heightAboveGround": round(state["heightAboveGround"], 2),
            "coins": state["coins"],
        },
        "nearest_enemy": (
            {
                "dist": round(_distance(mario_pos, nearest["pos"]), 2),
                "interactType": nearest["interactType"],
            }
            if nearest
            else None
        ),
        "enemyCount": len(enemies),
    }
    blob = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()
    return {
        "cell_id": hashlib.sha1(blob).hexdigest(),
        "canonical": canonical,
    }
