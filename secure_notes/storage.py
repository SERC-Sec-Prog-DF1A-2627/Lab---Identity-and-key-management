"""SQLite keeps note records and short-lived sign-in flows on the server."""
import json
import sqlite3
import time
from contextlib import contextmanager


@contextmanager
def database(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialise(path):
    with database(path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY, owner TEXT NOT NULL, backend TEXT NOT NULL,
                key_ref TEXT NOT NULL, ciphertext BLOB NOT NULL
            );
            CREATE TABLE IF NOT EXISTS auth_flows (
                handle TEXT PRIMARY KEY, payload TEXT NOT NULL, expires INTEGER NOT NULL
            );
        """)


def save_flow(path, handle, flow):
    now = int(time.time())
    with database(path) as db:
        db.execute("DELETE FROM auth_flows WHERE expires <= ?", (now,))
        db.execute("INSERT INTO auth_flows VALUES (?, ?, ?)",
                   (handle, json.dumps(flow), now + 600))


def take_flow(path, handle):
    with database(path) as db:
        row = db.execute(
            "DELETE FROM auth_flows WHERE handle = ? RETURNING payload, expires",
            (handle,),
        ).fetchone()
    if row and row["expires"] > int(time.time()):
        return json.loads(row["payload"])
    return None


def add_note(path, owner, backend, key_ref, ciphertext):
    with database(path) as db:
        row = db.execute("""
            INSERT INTO notes (owner, backend, key_ref, ciphertext)
            VALUES (?, ?, ?, ?) RETURNING id
        """, (owner, backend, key_ref, ciphertext)).fetchone()
    return row["id"]


def list_notes(path, owner):
    with database(path) as db:
        return db.execute("SELECT id, backend, key_ref FROM notes WHERE owner = ? ORDER BY id",
                          (owner,)).fetchall()


def get_note(path, note_id, owner):
    with database(path) as db:
        return db.execute("SELECT * FROM notes WHERE id = ? AND owner = ?",
                          (note_id, owner)).fetchone()
