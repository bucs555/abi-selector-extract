'''SQLite persistence for extracted ABI records.'''

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

SCHEMA = '''
CREATE TABLE IF NOT EXISTS abi_signatures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('function', 'event')),
    name TEXT NOT NULL,
    signature TEXT NOT NULL,
    selector TEXT,
    topic TEXT,
    anonymous INTEGER NOT NULL DEFAULT 0,
    UNIQUE(source, kind, signature)
);
CREATE INDEX IF NOT EXISTS idx_abi_kind ON abi_signatures(kind);
CREATE INDEX IF NOT EXISTS idx_abi_selector ON abi_signatures(selector);
'''


def connect(path: str | Path) -> sqlite3.Connection:
    db_path = Path(path)
    if db_path.parent and str(db_path.parent) != '.':
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def save_records(conn: sqlite3.Connection, records: Iterable[dict], source: str) -> int:
    init_db(conn)
    rows = []
    for record in records:
        rows.append(
            (
                source,
                record['kind'],
                record.get('name', ''),
                record['signature'],
                record.get('selector'),
                record.get('topic'),
                1 if record.get('anonymous') else 0,
            )
        )
    with conn:
        conn.executemany(
            '''
            INSERT INTO abi_signatures (source, kind, name, signature, selector, topic, anonymous)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(source, kind, signature) DO UPDATE SET
                name=excluded.name,
                selector=excluded.selector,
                topic=excluded.topic,
                anonymous=excluded.anonymous
            ''',
            rows,
        )
    return len(rows)


def fetch_records(conn: sqlite3.Connection, kind: str | None = None) -> list[sqlite3.Row]:
    init_db(conn)
    if kind:
        cur = conn.execute(
            'SELECT * FROM abi_signatures WHERE kind = ? ORDER BY name, signature',
            (kind,),
        )
    else:
        cur = conn.execute('SELECT * FROM abi_signatures ORDER BY kind, name, signature')
    return list(cur.fetchall())
