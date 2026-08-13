"""SQLite schema for the gameplay capture DB (plan 05 / 07 Deliverable 3+4).

Versioned; bump SCHEMA_VERSION on any breaking change and add a migration
in db.py before applying new DDL.
"""

SCHEMA_VERSION = 2

EVENTS_DDL = """
CREATE TABLE IF NOT EXISTS events (
    event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    segment_id TEXT,
    agent      TEXT,
    game_frame INTEGER,
    event_type TEXT NOT NULL,
    payload    TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id, event_type);
CREATE INDEX IF NOT EXISTS idx_events_segment ON events(segment_id);
"""

DDL = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id    TEXT PRIMARY KEY,
    created_at    TEXT NOT NULL,
    engine_commit TEXT,
    env_setup     TEXT,
    note          TEXT
);

CREATE TABLE IF NOT EXISTS segments (
    segment_id            TEXT PRIMARY KEY,
    session_id            TEXT NOT NULL REFERENCES sessions(session_id),
    intent                TEXT,
    intent_success        INTEGER,
    classify_notes        TEXT,
    start_game_frame      INTEGER,
    end_game_frame        INTEGER,
    frame_count           INTEGER,
    condition_cell_id     TEXT,
    condition_fingerprint TEXT,
    created_at            TEXT NOT NULL,
    classified_at         TEXT
);

CREATE TABLE IF NOT EXISTS frames (
    segment_id  TEXT NOT NULL REFERENCES segments(segment_id),
    frame_idx   INTEGER NOT NULL,
    game_frame  INTEGER NOT NULL,
    agent       TEXT NOT NULL,
    action_index INTEGER,
    input       TEXT,
    state       TEXT,
    PRIMARY KEY (segment_id, frame_idx, agent)
);

CREATE INDEX IF NOT EXISTS idx_frames_segment ON frames(segment_id, frame_idx);

CREATE TABLE IF NOT EXISTS condition_cells (
    cell_id       TEXT PRIMARY KEY,
    fingerprint   TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    segment_count INTEGER NOT NULL DEFAULT 0
);
""" + EVENTS_DDL
