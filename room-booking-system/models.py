import sqlite3
from contextlib import contextmanager

DB_PATH = "booking.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                location TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL REFERENCES rooms(id),
                user_id INTEGER NOT NULL REFERENCES users(id),
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                purpose TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Seed rooms only if empty
        existing = db.execute("SELECT COUNT(*) AS c FROM rooms").fetchone()["c"]
        if existing == 0:
            sample_rooms = [
                ("Discussion Room A", 6, "Library - 2nd Floor"),
                ("Discussion Room B", 6, "Library - 2nd Floor"),
                ("Seminar Hall 1", 30, "Academic Block - Ground Floor"),
                ("Project Lab", 12, "CS Department - 3rd Floor"),
                ("Quiet Pod 1", 2, "Library - 1st Floor"),
            ]
            db.executemany(
                "INSERT INTO rooms (name, capacity, location) VALUES (?, ?, ?)",
                sample_rooms,
            )


def has_conflict(db, room_id, start_time, end_time, exclude_booking_id=None):
    """Two ranges [s1,e1) and [s2,e2) overlap if s1 < e2 and s2 < e1."""
    query = """
        SELECT id FROM bookings
        WHERE room_id = ?
          AND start_time < ?
          AND end_time > ?
    """
    params = [room_id, end_time, start_time]
    if exclude_booking_id:
        query += " AND id != ?"
        params.append(exclude_booking_id)
    return db.execute(query, params).fetchone() is not None
