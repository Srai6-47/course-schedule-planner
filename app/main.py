"""The web API, which also serves the page in static/."""

import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from app import db
from app.models import Course, ScheduleRequest, ScheduleResponse
from app.ranking import is_allowed, rank
from app.scheduler import generate_schedules

# Combinations grow exponentially with the number of courses, so cap the work.
SEARCH_LIMIT = 5000
MAX_RETURNED = 50


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = db.connect()
    try:
        db.init_db(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Course Schedule Planner", lifespan=lifespan)

Database = Annotated[sqlite3.Connection, Depends(db.get_db)]


@app.get("/api/courses")
def get_courses(conn: Database) -> list[Course]:
    return db.list_courses(conn)


@app.post("/api/schedules")
def create_schedules(request: ScheduleRequest, conn: Database) -> ScheduleResponse:
    options = []
    blocked = []
    for code in request.course_codes:
        # Times the student typed in replace the stored ones for that course.
        sections = [s for s in request.custom_sections if s.course_code == code]
        if not sections:
            if not db.is_offered(conn, code, request.term):
                raise HTTPException(404, f"{code} is not listed for {request.term}")
            sections = db.sections_for(conn, code)
        allowed = [
            section
            for section in sections
            if is_allowed(section, request.constraints)
        ]
        if not allowed:
            blocked.append(code)
        options.append(allowed)

    if blocked:
        return ScheduleResponse(
            schedules=[], total_found=0, truncated=False, blocked_courses=blocked
        )

    try:
        # Ask for one extra to learn whether the search hit the limit.
        found = generate_schedules(options, limit=SEARCH_LIMIT + 1)
    except NotImplementedError as error:
        raise HTTPException(501, str(error)) from error

    truncated = len(found) > SEARCH_LIMIT
    found = found[:SEARCH_LIMIT]
    return ScheduleResponse(
        schedules=rank(found, request.sort_by)[:MAX_RETURNED],
        total_found=len(found),
        truncated=truncated,
        blocked_courses=[],
    )


# Mounted last so it doesn't hide the /api routes.
app.mount(
    "/",
    StaticFiles(directory=Path(__file__).parent / "static", html=True),
    name="static",
)
