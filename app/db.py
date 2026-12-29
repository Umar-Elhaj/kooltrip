"""SQLite storage for trips and the action log."""
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS trips (
    id TEXT PRIMARY KEY,
    traveller_id TEXT NOT NULL,
    request TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id TEXT NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""
# Columns added after the first version; existing databases are upgraded, not erased.
NEW_COLUMNS = {
    "trips": {"brief": "TEXT", "plans": "TEXT", "question": "TEXT", "chosen_plan": "TEXT", "bookings": "TEXT",
              "disruption": "TEXT", "repair": "TEXT"},
    "events": {"data": "TEXT"},
}
JSON_COLUMNS = ("brief", "plans", "bookings", "disruption", "repair")


@contextmanager
def connect():
    default = Path(__file__).parent.parent / "kooltrip.db"
    conn = sqlite3.connect(os.getenv("KOOLTRIP_DB", str(default)))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        for table, columns in NEW_COLUMNS.items():
            existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
            for name, kind in columns.items():
                if name not in existing:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
        # A restart interrupts any planning in progress.
        conn.execute("UPDATE trips SET status = 'received' WHERE status = 'planning'")
        conn.execute("UPDATE trips SET status = 'disrupted' WHERE status = 'repairing'")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _log(conn, trip_id: str, kind: str, message: str, data: dict | None = None) -> None:
    conn.execute("INSERT INTO events (trip_id, kind, message, created_at, data) VALUES (?, ?, ?, ?, ?)",
                 (trip_id, kind, message, _now(), json.dumps(data) if data is not None else None))


def create_trip(traveller_id: str, request: str) -> dict:
    trip_id = uuid.uuid4().hex
    with connect() as conn:
        conn.execute("INSERT INTO trips (id, traveller_id, request, status, created_at) VALUES (?, ?, ?, 'received', ?)",
                     (trip_id, traveller_id, request, _now()))
        _log(conn, trip_id, "request_received", "Trip request saved")
    return get_trip(trip_id)


def get_trip(trip_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()
        if row is None:
            return None
        trip = dict(row)
        for column in JSON_COLUMNS:
            trip[column] = json.loads(trip[column]) if trip[column] else None
        rows = conn.execute("SELECT kind, message, data, created_at FROM events WHERE trip_id = ? ORDER BY id", (trip_id,))
        trip["events"] = [{**dict(e), "data": json.loads(e["data"]) if e["data"] else None} for e in rows]
        return trip


def delete_trip(trip_id: str) -> bool:
    with connect() as conn:
        return conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,)).rowcount > 0


def start_planning(trip_id: str, reply: str | None) -> bool:
    """Only one planning run at a time, and never after approval."""
    with connect() as conn:
        changed = conn.execute(
            "UPDATE trips SET status = 'planning' WHERE id = ? AND status IN ('received', 'question', 'plans_ready')", (trip_id,)).rowcount
        if not changed:
            return False
        if reply:
            conn.execute("UPDATE trips SET request = request || char(10) || 'Question: ' || COALESCE(question, '') || char(10) || 'Answer: ' || ? WHERE id = ?",
                         (reply, trip_id))
        conn.execute("UPDATE trips SET plans = NULL, question = NULL WHERE id = ?", (trip_id,))
        _log(conn, trip_id, "planning_started", "The agent started planning")
        return True


def log_step(trip_id: str, code: str, data: dict) -> None:
    with connect() as conn:
        if conn.execute("SELECT 1 FROM trips WHERE id = ?", (trip_id,)).fetchone():
            _log(conn, trip_id, code, "Agent step", data)


def finish_planning(trip_id: str, outcome: dict | None) -> None:
    """Save the result. Without a usable result the trip can be planned again."""
    kind = outcome["type"] if outcome else "interrupted"
    with connect() as conn:
        if not conn.execute("SELECT 1 FROM trips WHERE id = ? AND status = 'planning'", (trip_id,)).fetchone():
            return
        if kind == "plans":
            conn.execute("UPDATE trips SET status = 'plans_ready', plans = ?, brief = ? WHERE id = ?",
                         (json.dumps(outcome["plans"]), json.dumps(outcome["brief"]), trip_id))
            _log(conn, trip_id, "plans_ready", f"{len(outcome['plans'])} plans waiting for approval")
        elif kind == "question":
            conn.execute("UPDATE trips SET status = 'question', question = ? WHERE id = ?", (outcome["question"], trip_id))
            _log(conn, trip_id, "question", outcome["question"])
        else:
            conn.execute("UPDATE trips SET status = 'received' WHERE id = ?", (trip_id,))
            _log(conn, trip_id, "planning_stopped", outcome["code"] if outcome else "interrupted")


def approve_plan(trip_id: str, plan_id: str, bookings: list[dict]) -> bool:
    with connect() as conn:
        changed = conn.execute(
            "UPDATE trips SET status = 'booked', chosen_plan = ?, bookings = ? WHERE id = ? AND status = 'plans_ready'",
            (plan_id, json.dumps(bookings), trip_id)).rowcount
        if changed:
            _log(conn, trip_id, "approved", f"A person approved plan {plan_id}")
            _log(conn, trip_id, "booked", "Simulated bookings created", {"bookings": bookings})
        return bool(changed)


def _move(conn, trip_id: str, before: tuple, after: str, **columns) -> bool:
    """Change the status only from an expected one, so a double click does nothing."""
    fields = "".join(f", {name} = ?" for name in columns)
    marks = ", ".join("?" * len(before))
    return conn.execute(f"UPDATE trips SET status = ?{fields} WHERE id = ? AND status IN ({marks})",
                        (after, *(json.dumps(v) for v in columns.values()), trip_id, *before)).rowcount > 0


def report_delay(trip_id: str, disruption: dict) -> bool:
    with connect() as conn:
        changed = _move(conn, trip_id, ("booked",), "disrupted", disruption=disruption)
        if changed:
            _log(conn, trip_id, "delay_reported", f"Flight {disruption['leg']} delayed")
        return changed


def start_repair(trip_id: str) -> bool:
    with connect() as conn:
        changed = _move(conn, trip_id, ("disrupted",), "repairing")
        if changed:
            _log(conn, trip_id, "repair_started", "The agent started the repair")
        return changed


def finish_repair(trip_id: str, outcome: dict | None) -> None:
    with connect() as conn:
        if outcome and outcome["type"] == "repair":
            if _move(conn, trip_id, ("repairing",), "repair_ready", repair=outcome["repair"]):
                _log(conn, trip_id, "repair_ready", "Repair waiting for approval")
        elif _move(conn, trip_id, ("repairing",), "disrupted"):
            _log(conn, trip_id, "repair_stopped", outcome["code"] if outcome else "interrupted")


def approve_repair(trip_id: str, bookings: list[dict], message_count: int) -> bool:
    with connect() as conn:
        changed = _move(conn, trip_id, ("repair_ready",), "repaired", bookings=bookings)
        if changed:
            _log(conn, trip_id, "repair_approved", "A person approved the repair")
            _log(conn, trip_id, "rebooked", "Simulated bookings updated", {"bookings": bookings})
            if message_count:
                _log(conn, trip_id, "messages_sent", "Simulated messages sent", {"count": message_count})
        return changed


def planning_runs_today() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM usage WHERE day = ?", (_now()[:10],)).fetchone()[0]


def count_planning_run() -> None:
    """Kept apart from trips, so deleting a trip does not reset the daily limit."""
    with connect() as conn:
        conn.execute("INSERT INTO usage (day) VALUES (?)", (_now()[:10],))
