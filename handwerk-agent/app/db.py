import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .config import DATA_DIR

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  token TEXT NOT NULL UNIQUE,
  lang TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'neu',
  urgency TEXT NOT NULL DEFAULT 'normal',
  bot_paused INTEGER NOT NULL DEFAULT 0,
  needs_human TEXT,
  data TEXT NOT NULL DEFAULT '{}',
  history TEXT NOT NULL DEFAULT '[]',
  maintenance_due TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  sender TEXT NOT NULL,
  text TEXT NOT NULL,
  image TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS appointments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  start TEXT NOT NULL,
  reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'angefragt',
  created_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS one_booking_per_slot
  ON appointments(start) WHERE status IN ('angefragt', 'bestaetigt');
CREATE TABLE IF NOT EXISTS quotes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  items TEXT NOT NULL,
  net_cents INTEGER NOT NULL,
  vat_cents INTEGER NOT NULL,
  gross_cents INTEGER NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'entwurf',
  created_at TEXT NOT NULL,
  last_contact_at TEXT
);
CREATE TABLE IF NOT EXISTS push_subscriptions (
  endpoint TEXT PRIMARY KEY,
  subscription TEXT NOT NULL,
  lang TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def tx():
    con = sqlite3.connect(DATA_DIR / "agent.db", timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def init() -> None:
    (DATA_DIR / "bilder").mkdir(parents=True, exist_ok=True)
    with tx() as con:
        con.executescript(SCHEMA)


def _case(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    case = dict(row)
    case["data"] = json.loads(case["data"])
    case["history"] = json.loads(case["history"])
    return case


def create_case(lang: str) -> dict:
    token = secrets.token_urlsafe(24)
    with tx() as con:
        con.execute(
            "INSERT INTO cases(token, lang, created_at, updated_at) VALUES (?,?,?,?)",
            (token, lang, now(), now()),
        )
    return case_by_token(token)


def case_by_token(token: str) -> dict | None:
    with tx() as con:
        return _case(con.execute("SELECT * FROM cases WHERE token=?", (token,)).fetchone())


def case_by_id(case_id: int) -> dict | None:
    with tx() as con:
        return _case(con.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone())


def all_cases() -> list[dict]:
    with tx() as con:
        return [_case(r) for r in con.execute("SELECT * FROM cases ORDER BY updated_at DESC, id DESC")]


_CASE_COLUMNS = {"lang", "status", "urgency", "bot_paused", "needs_human", "data", "history", "maintenance_due"}


def update_case(case_id: int, **fields) -> None:
    unknown = set(fields) - _CASE_COLUMNS
    if unknown:
        raise ValueError(f"unknown case columns: {unknown}")
    for key in ("data", "history"):
        if key in fields:
            fields[key] = json.dumps(fields[key], ensure_ascii=False)
    assignments = ", ".join(f"{k}=?" for k in fields)
    with tx() as con:
        con.execute(f"UPDATE cases SET {assignments}, updated_at=? WHERE id=?", (*fields.values(), now(), case_id))


def add_message(case_id: int, sender: str, text: str, image: str | None = None) -> None:
    with tx() as con:
        con.execute(
            "INSERT INTO messages(case_id, sender, text, image, created_at) VALUES (?,?,?,?,?)",
            (case_id, sender, text, image, now()),
        )
        con.execute("UPDATE cases SET updated_at=? WHERE id=?", (now(), case_id))


def rows(sql: str, *args) -> list[dict]:
    with tx() as con:
        return [dict(r) for r in con.execute(sql, args)]


def delete_case(case_id: int) -> None:
    """Delete a customer completely: row, chat, appointments, quotes and photos."""
    images = rows("SELECT image FROM messages WHERE case_id=? AND image IS NOT NULL", case_id)
    with tx() as con:
        con.execute("DELETE FROM cases WHERE id=?", (case_id,))
    for item in images:
        (DATA_DIR / "bilder" / item["image"]).unlink(missing_ok=True)
