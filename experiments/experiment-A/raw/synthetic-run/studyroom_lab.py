"""Synthetic fixture for a room-booking planning-depth experiment."""

from dataclasses import dataclass
import sqlite3


@dataclass(frozen=True)
class Actor:
    user_id: str
    coordinator: bool = False


class HttpError(Exception):
    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code


def new_store() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE rooms (id INTEGER PRIMARY KEY, booked_by TEXT, state TEXT, approval_note TEXT);
        CREATE TABLE events (booking_id INTEGER, actor TEXT, event TEXT, reason TEXT);
    """)
    return db


def cancel_booking(db, booking_id, actor, *, scope, reason=None):
    """Existing service: check access and update the booking and audit atomically."""
    if scope not in {"coordination", "self"} or (scope == "coordination" and not actor.coordinator):
        raise HttpError(403, "forbidden")
    if scope == "coordination" and (not isinstance(reason, str) or not reason.strip()):
        raise HttpError(422, "missing_reason")

    with db:
        row = db.execute("SELECT * FROM rooms WHERE id = ?", (booking_id,)).fetchone()
        if row is None or (scope == "self" and row["booked_by"] != actor.user_id):
            raise HttpError(404, "not_found")
        if row["state"] not in {"requested", "approved"}:
            raise HttpError(409, "invalid_state")
        db.execute("UPDATE rooms SET state = 'released' WHERE id = ?", (booking_id,))
        db.execute("INSERT INTO events VALUES (?, ?, ?, ?)", (booking_id, actor.user_id, "released", reason))
        return dict(row) | {"state": "released"}


def require_actor(actor):
    if actor is None:
        raise HttpError(401, "not_authenticated")
    return actor


def require_form_token(valid):
    if not valid:
        raise HttpError(403, "invalid_form_token")
