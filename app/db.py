"""SQLite storage for courses, sections and meeting times."""

import json
import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path

from app.models import Course, Meeting, Section

SEED_FILE = Path(__file__).parent / "courses.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS course (
    code  TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    terms TEXT NOT NULL  -- comma-separated, such as "Fall,Spring"
);
CREATE TABLE IF NOT EXISTS section (
    id          TEXT PRIMARY KEY,
    course_code TEXT NOT NULL REFERENCES course(code),
    instructor  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meeting (
    section_id TEXT NOT NULL REFERENCES section(id),
    day        TEXT NOT NULL,
    start_min  INTEGER NOT NULL,
    end_min    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS section_by_course ON section(course_code);
CREATE INDEX IF NOT EXISTS meeting_by_section ON meeting(section_id);
"""


def connect() -> sqlite3.Connection:
    path = os.environ.get("PLANNER_DB", "planner.db")
    # FastAPI may open and use a request's connection on different threads.
    # That is safe here because each request gets its own connection.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request, always closed."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


def init_db(conn: sqlite3.Connection) -> None:
    """Create the tables, and load courses.json if there are no courses."""
    conn.executescript(SCHEMA)
    if conn.execute("SELECT 1 FROM course LIMIT 1").fetchone():
        return

    with conn:  # one transaction: load everything or nothing
        for course in json.loads(SEED_FILE.read_text()):
            conn.execute(
                "INSERT INTO course VALUES (?, ?, ?)",
                (course["code"], course["title"], ",".join(course["terms"])),
            )
            for section in course["sections"]:
                conn.execute(
                    "INSERT INTO section VALUES (?, ?, ?)",
                    (section["id"], course["code"], section["instructor"]),
                )
                for day in section["days"]:
                    conn.execute(
                        "INSERT INTO meeting VALUES (?, ?, ?, ?)",
                        (section["id"], day, section["start"], section["end"]),
                    )


def list_courses(conn: sqlite3.Connection) -> list[Course]:
    rows = conn.execute("SELECT code, title, terms FROM course ORDER BY code")
    return [
        Course(code=row["code"], title=row["title"], terms=row["terms"].split(","))
        for row in rows
    ]


def course_exists(conn: sqlite3.Connection, code: str) -> bool:
    row = conn.execute("SELECT 1 FROM course WHERE code = ?", (code,)).fetchone()
    return row is not None


def sections_for(conn: sqlite3.Connection, code: str) -> list[Section]:
    # LEFT JOIN keeps online sections, which have no meeting rows.
    rows = conn.execute(
        """
        SELECT s.id, s.instructor, m.day, m.start_min, m.end_min
        FROM section s LEFT JOIN meeting m ON m.section_id = s.id
        WHERE s.course_code = ?
        ORDER BY s.id, m.rowid
        """,
        (code,),
    )
    sections: dict[str, Section] = {}
    for row in rows:
        section = sections.setdefault(
            row["id"],
            Section(
                id=row["id"],
                course_code=code,
                instructor=row["instructor"],
                meetings=[],
            ),
        )
        if row["day"] is not None:
            section.meetings.append(
                Meeting(day=row["day"], start=row["start_min"], end=row["end_min"])
            )
    return list(sections.values())
