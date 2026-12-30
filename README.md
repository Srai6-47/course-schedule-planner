# Course Schedule Planner

Pick a semester, your courses and your limits, and get every conflict-free schedule, ranked by
fewest days on campus and then least idle time between classes.

![A weekly schedule found by the planner](docs/screenshot.png)

## Run it

Needs Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000. Interactive API docs are at http://localhost:8000/docs.

Or with Docker:

```bash
docker build -t course-planner .
docker run -p 8000:8000 course-planner
```

## Test it

```bash
pytest
```

## How it works

1. `app/db.py` loads each chosen course's sections from SQLite.
2. `app/ranking.py` drops sections that break the student's limits.
3. `app/scheduler.py` runs a backtracking search. It picks one section per course
   and abandons a partial schedule as soon as two sections overlap, instead of
   building every combination and checking it afterwards.
4. `app/ranking.py` sorts the results, and `app/main.py` returns the best 50.

The number of combinations grows exponentially with the number of courses, so
the search stops after 5,000 schedules and the response says when that happened.

## Course data

`app/courses.json` lists the undergraduate CS lecture courses that Stevens
Institute of Technology's [2026-2027 catalog](https://stevens.catalog.prod.coursedog.com/courses)
says it usually offers in fall, spring or both. **The sections and meeting times are made up**,
because the public catalog doesn't include them. This is a student project, not
an official Stevens tool.

Times are minutes after midnight (9:30 AM is 570). The file is only read when
the database is empty, so delete `planner.db` and restart after editing it.
