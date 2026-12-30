# Course Schedule Planner

Pick your courses and limits, and get every conflict-free schedule, ranked by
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

The included courses are made-up sample data in `app/sample_courses.json`.
