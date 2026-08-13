"""Gameplay capture DB (SQLite). Writes sessions/segments/frames/condition_cells."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone

from . import schema


def utcnow():
    return datetime.now(timezone.utc).isoformat()


class GameplayDB:
    def __init__(self, path):
        self.path = str(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(schema.DDL)
        row = self.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        if row is None:
            self.conn.execute(
                "INSERT INTO meta(key, value) VALUES('schema_version', ?)",
                (schema.SCHEMA_VERSION,),
            )
            self.conn.commit()
        elif int(row["value"]) < schema.SCHEMA_VERSION:
            self._migrate(int(row["value"]))
        elif int(row["value"]) > schema.SCHEMA_VERSION:
            raise RuntimeError(
                f"DB schema v{row['value']} newer than code v{schema.SCHEMA_VERSION}"
            )

    def _migrate(self, from_version):
        if from_version == 1:
            self.conn.executescript(schema.EVENTS_DDL)
        self.conn.execute(
            "UPDATE meta SET value=? WHERE key='schema_version'",
            (schema.SCHEMA_VERSION,),
        )
        self.conn.commit()

    def close(self):
        self.conn.commit()
        self.conn.close()

    def create_session(self, engine_commit=None, env_setup=None, note=None):
        session_id = uuid.uuid4().hex
        self.conn.execute(
            "INSERT INTO sessions(session_id, created_at, engine_commit, env_setup, note) VALUES(?, ?, ?, ?, ?)",
            (session_id, utcnow(), engine_commit, json.dumps(env_setup) if env_setup else None, note),
        )
        self.conn.commit()
        return session_id

    def begin_segment(self, session_id, intent, start_game_frame, fingerprint):
        cell_id = fingerprint["cell_id"]
        segment_id = uuid.uuid4().hex
        self.conn.execute(
            "INSERT INTO segments(segment_id, session_id, intent, start_game_frame, frame_count, condition_cell_id, condition_fingerprint, created_at) "
            "VALUES(?, ?, ?, ?, 0, ?, ?, ?)",
            (segment_id, session_id, intent, start_game_frame, cell_id, json.dumps(fingerprint), utcnow()),
        )
        self.conn.execute(
            "INSERT INTO condition_cells(cell_id, fingerprint, first_seen_at, segment_count) VALUES(?, ?, ?, 0) "
            "ON CONFLICT(cell_id) DO NOTHING",
            (cell_id, json.dumps(fingerprint), utcnow()),
        )
        self.conn.commit()
        return segment_id

    def write_frame(self, segment_id, frame_idx, game_frame, agent, action_index, input_struct, state):
        self.conn.execute(
            "INSERT INTO frames(segment_id, frame_idx, game_frame, agent, action_index, input, state) VALUES(?, ?, ?, ?, ?, ?, ?)",
            (
                segment_id,
                frame_idx,
                game_frame,
                agent,
                action_index,
                json.dumps(input_struct),
                json.dumps(state),
            ),
        )

    def end_segment(self, segment_id, end_game_frame, success=None, notes=None):
        classified_at = utcnow() if success is not None else None
        frame_count = self.conn.execute(
            "SELECT COUNT(*) AS n FROM frames WHERE segment_id = ?", (segment_id,)
        ).fetchone()["n"]
        row = self.conn.execute(
            "SELECT condition_cell_id FROM segments WHERE segment_id = ?", (segment_id,)
        ).fetchone()
        self.conn.execute(
            "UPDATE condition_cells SET segment_count = segment_count + 1 WHERE cell_id = ?",
            (row["condition_cell_id"],),
        )
        self.conn.execute(
            "UPDATE segments SET end_game_frame = ?, frame_count = ?, intent_success = ?, classify_notes = ?, classified_at = ? WHERE segment_id = ?",
            (end_game_frame, frame_count, success, notes, classified_at, segment_id),
        )
        self.conn.commit()

    def get_segment(self, segment_id):
        return self.conn.execute(
            "SELECT * FROM segments WHERE segment_id = ?", (segment_id,)
        ).fetchone()

    def get_session(self, session_id):
        return self.conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()

    def read_segment_frames(self, segment_id):
        return self.conn.execute(
            "SELECT * FROM frames WHERE segment_id = ? ORDER BY frame_idx", (segment_id,)
        ).fetchall()

    def write_event(self, session_id, segment_id, agent, game_frame, event_type, payload):
        self.conn.execute(
            "INSERT INTO events(session_id, segment_id, agent, game_frame, event_type, payload, created_at) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (session_id, segment_id, agent, game_frame, event_type, json.dumps(payload), utcnow()),
        )
        self.conn.commit()

    def get_events(self, segment_id=None, event_type=None, limit=1000):
        sql = "SELECT * FROM events WHERE 1=1"
        params = []
        if segment_id is not None:
            sql += " AND segment_id = ?"
            params.append(segment_id)
        if event_type is not None:
            sql += " AND event_type = ?"
            params.append(event_type)
        sql += " ORDER BY event_id LIMIT ?"
        params.append(limit)
        return self.conn.execute(sql, params).fetchall()

    def count_segments(self):
        return self.conn.execute("SELECT COUNT(*) AS n FROM segments").fetchone()["n"]

    def count_frames(self):
        return self.conn.execute("SELECT COUNT(*) AS n FROM frames").fetchone()["n"]

    def sample_frames(self, segment_id, limit=3):
        return self.conn.execute(
            "SELECT * FROM frames WHERE segment_id = ? ORDER BY frame_idx LIMIT ?",
            (segment_id, limit),
        ).fetchall()

    def condition_cells(self):
        return self.conn.execute(
            "SELECT cell_id, segment_count FROM condition_cells ORDER BY first_seen_at"
        ).fetchall()
