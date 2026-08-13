"""Recorder: wraps SM64_ENV so each step also writes (input, state) rows to a segment.

Inputs are captured as the raw controller values (stickX, stickY, A, B, Z) plus the
action-book index; state is the canonical per-agent dict from sm64_env.infos, so
serialization stays single-sourced.
"""

import sm64_env

from .fingerprint import compute_fingerprint


class Recorder:
    def __init__(self, env, db, session_id, agent):
        self.env = env
        self.db = db
        self.session_id = session_id
        self.agent = agent
        self.segment_id = None
        self.frame_idx = 0
        self.game_frame = 0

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
        return self.segment_id

    def end_segment(self, success=None, notes=None):
        if self.segment_id is None:
            return None
        self.db.end_segment(self.segment_id, self.game_frame, success=success, notes=notes)
        sid, self.segment_id = self.segment_id, None
        return sid

    def step(self, actions):
        input_structs = {
            name: sm64_env.make_action_struct(self.env.ACTION_BOOK[actions[name]])
            for name in actions
        }
        obs, rew, term, trunc, infos = self.env.step(actions)
        if self.segment_id is not None:
            for name in actions:
                raw = {
                    "stickX": input_structs[name].stickX,
                    "stickY": input_structs[name].stickY,
                    "A": bool(input_structs[name].buttonInput[0]),
                    "B": bool(input_structs[name].buttonInput[1]),
                    "Z": bool(input_structs[name].buttonInput[2]),
                }
                self.db.write_frame(
                    self.segment_id,
                    self.frame_idx,
                    self.game_frame,
                    name,
                    actions[name],
                    raw,
                    infos[name],
                )
            self.game_frame += self.env.FRAME_SKIP
            self.frame_idx += 1
        return obs, rew, term, trunc, infos
