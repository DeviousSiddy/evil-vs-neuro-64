"""Telemetry events derived from per-step state deltas (plan 07 D5.2).

The DB event stream is the ground truth; log lines are a mirror for humans.
Detectable without C-side hooks: damage_taken, coin_gained, death, spawn.
segment_start / segment_end / intent_issued are emitted by the Recorder;
kpi_scored is reserved for the plan 05 grader.
"""


class Telemetry:
    def __init__(self, db, logger=None):
        self.db = db
        self.log = logger
        self._prev = {}

    def diff(self, prev, cur):
        events = []
        hp_drop = prev["health"] - cur["health"]
        if hp_drop > 0:
            events.append(("damage_taken", {"amount": hp_drop}))
        coin_gain = cur["coins"] - prev["coins"]
        if coin_gain > 0:
            events.append(("coin_gained", {"amount": coin_gain}))
        prev_dead = prev["died"] or prev["health"] == 0
        cur_dead = cur["died"] or cur["health"] == 0
        if cur_dead and not prev_dead:
            events.append(("death", {"health": cur["health"]}))
        if not cur_dead and prev_dead:
            events.append(("spawn", {}))
        return events

    def observe(self, agent, state):
        prev = self._prev.get(agent)
        events = self.diff(prev, state) if prev is not None else []
        self._prev[agent] = state
        return events

    def emit(self, session_id, segment_id, agent, game_frame, event_type, payload):
        self.db.write_event(session_id, segment_id, agent, game_frame, event_type, payload)
        if self.log is not None:
            self.log.info(
                event_type,
                extra={
                    "session_id": session_id,
                    "segment_id": segment_id,
                    "agent": agent,
                    "game_frame": game_frame,
                    "event_type": event_type,
                    "payload": payload,
                },
            )
