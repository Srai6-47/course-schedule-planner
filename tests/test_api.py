from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app

# Fixed test data, so changing the real course list never breaks these tests.
TEST_COURSES = Path(__file__).parent / "sample_courses.json"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("PLANNER_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(db, "SEED_FILE", TEST_COURSES)
    with TestClient(app) as client:
        yield client


def test_lists_sample_courses(client):
    courses = client.get("/api/courses").json()
    assert {"code": "CS 310", "title": "Algorithms", "terms": ["Fall", "Spring"]} in courses


def test_serves_the_page(client):
    assert "Schedule planner" in client.get("/").text


def test_unknown_course_is_404(client):
    response = client.post("/api/schedules", json={"term": "Spring", "course_codes": ["XX 999"]})
    assert response.status_code == 404


@pytest.mark.parametrize("codes", [[], ["CS 201", "CS 201"]])
def test_rejects_empty_or_duplicate_courses(client, codes):
    response = client.post("/api/schedules", json={"term": "Spring", "course_codes": codes})
    assert response.status_code == 422


def test_reports_courses_blocked_by_constraints(client):
    response = client.post(
        "/api/schedules",
        json={
            "term": "Spring",
            "course_codes": ["CS 201", "CS 340"],
            "constraints": {"earliest_start": 800},
        },
    )
    assert response.json()["blocked_courses"] == ["CS 340"]


def test_returns_ranked_conflict_free_schedules(client):
    response = client.post(
        "/api/schedules", json={"term": "Spring", "course_codes": ["CS 201", "CS 310"]}
    )
    assert response.status_code == 200
    body = response.json()
    # 3 x 3 combinations, minus CS201-A with CS310-A, which overlap.
    assert body["total_found"] == 8
    assert body["truncated"] is False
    order = [(s["days_on_campus"], s["gap_minutes"]) for s in body["schedules"]]
    assert order == sorted(order)


def test_course_must_be_offered_in_the_chosen_term(client):
    fall = client.post(
        "/api/schedules", json={"term": "Fall", "course_codes": ["PH 111"]}
    )
    spring = client.post(
        "/api/schedules", json={"term": "Spring", "course_codes": ["PH 111"]}
    )
    assert fall.status_code == 200
    assert spring.status_code == 404


def test_shipped_course_file_loads(tmp_path, monkeypatch):
    monkeypatch.setenv("PLANNER_DB", str(tmp_path / "real.db"))
    with TestClient(app) as client:
        courses = client.get("/api/courses").json()
    assert {"code": "CS 334", "title": "Theory of Computation", "terms": ["Fall"]} in courses


def test_custom_sections_replace_stored_ones(client):
    own = {
        "id": "CS201-Z",
        "course_code": "CS 201",
        "instructor": "",
        "meetings": [
            {"day": "Mon", "start": 540, "end": 600},
            {"day": "Fri", "start": 900, "end": 950},
        ],
    }
    body = client.post(
        "/api/schedules",
        json={"term": "Spring", "course_codes": ["CS 201"], "custom_sections": [own]},
    ).json()
    assert [s["sections"] for s in body["schedules"]] == [[own]]


def test_custom_sections_allow_courses_outside_the_catalog(client):
    own = {"id": "XX999-A", "course_code": "XX 999", "instructor": "", "meetings": []}
    response = client.post(
        "/api/schedules",
        json={"term": "Fall", "course_codes": ["XX 999"], "custom_sections": [own]},
    )
    assert response.json()["total_found"] == 1
