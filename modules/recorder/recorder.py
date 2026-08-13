"""Recorder: wraps SM64_ENV so each step also writes (input, state) rows to a segment.

Inputs are captured as the raw controller values (stickX, stickY, A, B, Z) plus the
action-book index; state is the canonical per-agent dict from sm64_env.infos, so
serialization stays single-sourced. Also drives the telemetry event stream and keeps
a ring buffer of the last N steps for failure capture (plan 07 D5.2 / D5.4).
"""

import json
from collections import deque
from pathlib import Path

from .fingerprint import compute_fingerprint
from .telemetry import Telemetry


class Recorder:
    def __init__(self, env, db, session_id, agent, logger=None, ring_size=300):
        self.env = env
        self.db = db
        self.session_id = session_id
        self.agent = agent
        self.log = logger
        self.segment_id = None
        self.frame_idx = 0
        self.game_frame = 0
        self.ring = deque(maxlen=ring_size)
        self.telemetry = Telemetry(db, logger)

    @property
    def recording(self):
        return self.segment_id is not None

    def begin_segment(self, intent=None, notes=None):
        self.frame_idx = 0
        idx = self.env.AGENT_NAME_TO_INDEX[self.agent]
        fingerprint = compute_fingerprint(self.env.infos[idx])
        self.segment_id = self.db.begin_segment(
            self.session_id, intent, self.game_frame, fingerprint
        )
        cell_id = fingerprint["cell_id"]
        self.telemetry.emit(self.session_id, self.segment_id, self.agent, self.game_frame, "segment_start", {"intent": intent, "cell_id": cell_id})
        self.telemetry.emit(self.session_id, self.segment_id, self.agent, self.game_frame, "intent_issued", {"intent": intent})
        return self.segment_id

    def end_segment(self, success=None, notes=None):
        if self.segment_id is None:
            return None
        self.db.end_segment(self.segment_id, self.game_frame, success=success, notes=notes)
        sid = self.segment_id
        self.telemetry.emit(self.session_id, sid, self.agent, self.game_frame, "segment_end", {"intent_success": success, "notes": notes})
        self.segment_id = None
        return sid

    def failure_dump(self, path=None, notes="crash capture"):
        if self.segment_id is not None:
            self.end_segment(success=None, notes=notes)
        if path is None:
            path = Path.home() / "sm64" / "data" / "crash" / f"{self.session_id}.last.jsonl"
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            for rec in self.ring:
                fh.write(json.dumps(rec, default=str) + "\n")
        return str(path)

    def step(self, actions):
        import sm64_env

        input_structs = {
            name: sm64_env.make_action_struct(self.env.ACTION_BOOK[actions[name]])
            for name in actions
        }
        obs, rew, term, trunc, infos = self.env.step(actions)
        for name in actions:
            raw = {
                "stickX": input_structs[name].stickX,
                "stickY": input_structs[name].stickY,
                "A": bool(input_structs[name].buttonInput[0]),
                "B": bool(input_structs[name].buttonInput[1]),
                "Z": bool(input_structs[name].buttonInput[2]),
            }
            state = infos[name]
            if self.segment_id is not None:
                self.db.write_frame(
                    self.segment_id,
                    self.frame_idx,
                    self.game_frame,
                    name,
                    actions[name],
                    raw,
                    state,
                )
            self.ring.append(
                {
                    "frame_idx": self.frame_idx,
                    "game_frame": self.game_frame,
                    "agent": name,
                    "action_index": actions[name],
                    "input": raw,
                    "state": state,
                }
            )
            for event_type, payload in self.telemetry.observe(name, state):
                self.telemetry.emit(
                    self.session_id, self.segment_id, name, self.game_frame, event_type, payload
                )
        self.game_frame += self.env.FRAME_SKIP
        self.frame_idx += 1
        return obs, rew, term, trunc, infos
