"""Tests for the core algorithm in app/scheduler.py."""

from itertools import product

from app.models import Meeting, Section
from app.scheduler import generate_schedules, sections_conflict


def section(id, *meetings):
    """section("A1", ("Mon", 540, 600)) meets Monday 9:00 to 10:00."""
    return Section(
        id=id,
        course_code=id[0],
        instructor="Test",
        meetings=[Meeting(day=d, start=s, end=e) for d, s, e in meetings],
    )


def ids(schedules):
    return sorted([s.id for s in schedule] for schedule in schedules)


# Step 1: sections_conflict


def test_partial_overlap_conflicts():
    a = section("A1", ("Mon", 540, 600))
    b = section("B1", ("Mon", 570, 630))
    assert sections_conflict(a, b) is True
    assert sections_conflict(b, a) is True


def test_one_inside_the_other_conflicts():
    a = section("A1", ("Mon", 540, 720))
    b = section("B1", ("Mon", 600, 630))
    assert sections_conflict(a, b) is True
    assert sections_conflict(b, a) is True


def test_back_to_back_is_fine():
    a = section("A1", ("Mon", 540, 600))
    b = section("B1", ("Mon", 600, 660))
    assert sections_conflict(a, b) is False
    assert sections_conflict(b, a) is False


def test_same_time_on_different_days_is_fine():
    a = section("A1", ("Mon", 540, 600))
    b = section("B1", ("Tue", 540, 600))
    assert sections_conflict(a, b) is False


def test_checks_every_pair_of_meetings():
    a = section("A1", ("Mon", 540, 600), ("Wed", 540, 600))
    b = section("B1", ("Tue", 540, 600), ("Wed", 570, 630))
    assert sections_conflict(a, b) is True


def test_online_section_never_conflicts():
    a = section("A1")
    b = section("B1", ("Mon", 540, 600))
    assert sections_conflict(a, b) is False


# Step 2: generate_schedules


def test_docstring_example():
    a1 = section("A1", ("Mon", 540, 600))
    a2 = section("A2", ("Tue", 540, 600))
    b1 = section("B1", ("Mon", 540, 600))
    assert ids(generate_schedules([[a1, a2], [b1]], limit=10)) == [["A2", "B1"]]


def test_conflict_between_non_adjacent_courses():
    a = section("A1", ("Mon", 540, 600))
    b = section("B1", ("Tue", 540, 600))
    c = section("C1", ("Mon", 540, 600))
    assert generate_schedules([[a], [b], [c]], limit=10) == []


def test_course_with_no_sections_means_no_schedules():
    a = section("A1", ("Mon", 540, 600))
    assert generate_schedules([[a], []], limit=10) == []


def test_stops_at_limit():
    a = [section(f"A{i}") for i in range(5)]
    b = [section(f"B{i}") for i in range(5)]
    assert len(generate_schedules([a, b], limit=7)) == 7


def test_limit_prevents_exponential_work():
    # 10^12 combinations: this only finishes if the search really stops early.
    options = [[section(f"{c}{i}") for i in range(10)] for c in "ABCDEFGHIJKL"]
    assert len(generate_schedules(options, limit=100)) == 100


def test_prunes_dead_ends_early():
    # A1 and B1 always clash, so nothing after them should be explored.
    clash = [
        [section("A1", ("Mon", 540, 600))],
        [section("B1", ("Mon", 540, 600))],
    ]
    rest = [[section(f"{c}{i}") for i in range(10)] for c in "CDEFGHIJKL"]
    assert generate_schedules(clash + rest, limit=100) == []


def test_matches_brute_force():
    options = [
        [
            section(f"{course}{i}", ("Mon", 480 + 40 * i + 25 * c, 550 + 40 * i + 25 * c))
            for i in range(6)
        ]
        for c, course in enumerate("ABCD")
    ]

    def valid(combo):
        meetings = sorted((s.meetings[0].start, s.meetings[0].end) for s in combo)
        return all(end <= start for (_, end), (start, _) in zip(meetings, meetings[1:]))

    expected = [combo for combo in product(*options) if valid(combo)]
    assert expected  # guard against a test that checks nothing
    assert ids(generate_schedules(options, limit=10_000)) == ids(expected)
