"""
Conexión SQLite y bootstrap de esquema.
Usa sqlite3 estándar — sin ORM — para mínima dependencia.
"""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import os
DB_PATH = Path(os.environ.get("DB_PATH", str(Path(__file__).parent.parent / "golfapp.db")))

DDL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS players (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    handicap_index  REAL    NOT NULL CHECK(handicap_index BETWEEN -10 AND 54),
    active          INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS courses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    rating          REAL    NOT NULL,
    slope           INTEGER NOT NULL CHECK(slope BETWEEN 55 AND 155),
    par             INTEGER NOT NULL,
    -- JSON array de 18 enteros (índice de handicap por hoyo)
    hole_handicaps  TEXT    NOT NULL,
    -- JSON array de 18 enteros (par por hoyo)
    hole_pars       TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS rounds (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    date        TEXT    NOT NULL,
    course_id   INTEGER NOT NULL REFERENCES courses(id),
    -- JSON array: ["medal","skins","copenhague","altas_bajas"]
    game_types  TEXT    NOT NULL DEFAULT '["medal"]',
    status      TEXT    NOT NULL DEFAULT 'active'
                        CHECK(status IN ('active','completed')),
    -- Apuestas en COP por tipo de juego (JSON object)
    bet_config  TEXT    NOT NULL DEFAULT '{}',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    admin_pin   TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS round_players (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    round_id         INTEGER NOT NULL REFERENCES rounds(id) ON DELETE CASCADE,
    player_id        INTEGER NOT NULL REFERENCES players(id),
    playing_handicap INTEGER NOT NULL,
    -- Equipo para Copenhague: 'A' o 'B' (NULL si no aplica)
    team             TEXT,
    UNIQUE(round_id, player_id)
);

CREATE TABLE IF NOT EXISTS scores (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    round_id         INTEGER NOT NULL REFERENCES rounds(id) ON DELETE CASCADE,
    player_id        INTEGER NOT NULL REFERENCES players(id),
    hole             INTEGER NOT NULL CHECK(hole BETWEEN 1 AND 18),
    gross_score      INTEGER NOT NULL CHECK(gross_score >= 1),
    net_score        INTEGER NOT NULL,
    strokes_received INTEGER NOT NULL DEFAULT 0,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE(round_id, player_id, hole)
);

CREATE TABLE IF NOT EXISTS settlements (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    round_id    INTEGER NOT NULL REFERENCES rounds(id) ON DELETE CASCADE,
    player_id   INTEGER NOT NULL REFERENCES players(id),
    game_type   TEXT    NOT NULL,
    amount      REAL    NOT NULL,
    description TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);
"""


@contextmanager
def get_db():
    """Context manager que entrega una conexión con row_factory y autocommit."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Crea tablas si no existen y carga datos iniciales."""
    from backend.data.players import INITIAL_PLAYERS, INITIAL_COURSES

    with get_db() as conn:
        conn.executescript(DDL)

        # Migraciones para DBs antiguas
        try:
            conn.execute("ALTER TABLE rounds ADD COLUMN admin_pin TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '')"
            )
        except Exception:
            pass

        # PIN de administrador por defecto (solo si no existe)
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('admin_pin', '1234')"
        )

        # Jugadores iniciales (solo si la tabla está vacía)
        if conn.execute("SELECT COUNT(*) FROM players").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO players (name, handicap_index) VALUES (?, ?)",
                [(p["name"], p["handicap_index"]) for p in INITIAL_PLAYERS],
            )

        # Canchas iniciales (solo si la tabla está vacía)
        if conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
            conn.executemany(
                """INSERT INTO courses (name, rating, slope, par, hole_handicaps, hole_pars)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [
                    (
                        c["name"],
                        c["rating"],
                        c["slope"],
                        c["par"],
                        json.dumps(c["hole_handicaps"]),
                        json.dumps(c["hole_pars"]),
                    )
                    for c in INITIAL_COURSES
                ],
            )


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    """Convierte sqlite3.Row a dict ordinario."""
    return dict(row) if row else None


def rows_to_list(rows) -> list[dict]:
    return [dict(r) for r in rows]
