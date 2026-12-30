from app.models import Constraints, Meeting, Section
from app.ranking import is_allowed, rank, summarize


def section(id, *meetings):
    return Section(
        id=id,
        course_code=id[0],
        instructor="Test",
        meetings=[Meeting(day=d, start=s, end=e) for d, s, e in meetings],
    )


def test_constraints_are_inclusive_at_the_boundary():
    s = section("A1", ("Mon", 540, 600))
    assert is_allowed(s, Constraints(earliest_start=540, latest_end=600))
    assert not is_allowed(s, Constraints(earliest_start=541))
    assert not is_allowed(s, Constraints(latest_end=599))


def test_day_off_blocks_a_section_that_meets_that_day():
    s = section("A1", ("Mon", 540, 600), ("Fri", 540, 600))
    assert not is_allowed(s, Constraints(days_off=["Fri"]))
    assert is_allowed(s, Constraints(days_off=["Tue"]))


def test_summary_counts_days_and_gaps_within_each_day():
    result = summarize(
        [
            section("A1", ("Mon", 700, 760), ("Tue", 540, 600)),
            section("B1", ("Mon", 540, 600)),
        ]
    )
    assert result.days_on_campus == 2
    assert result.gap_minutes == 100


def test_rank_prefers_fewer_days_then_smaller_gaps():
    two_days = [section("A1", ("Mon", 540, 600)), section("B1", ("Tue", 540, 600))]
    big_gap = [section("A2", ("Mon", 540, 600)), section("B2", ("Mon", 800, 860))]
    small_gap = [section("A3", ("Mon", 540, 600)), section("B3", ("Mon", 610, 670))]
    ranked = rank([two_days, big_gap, small_gap])
    assert [r.sections[0].id for r in ranked] == ["A3", "A2", "A1"]


def test_break_blocks_overlapping_classes_only():
    lunch = Constraints(break_start=720, break_end=780)
    assert not is_allowed(section("A1", ("Mon", 700, 730)), lunch)
    assert not is_allowed(section("A1", ("Mon", 690, 800)), lunch)
    assert is_allowed(section("A1", ("Mon", 660, 720)), lunch)
    assert is_allowed(section("A1", ("Mon", 780, 840)), lunch)


def test_rank_by_gaps_puts_short_gaps_first():
    two_days = [section("A1", ("Mon", 540, 600)), section("B1", ("Tue", 540, 600))]
    one_day = [section("A2", ("Mon", 540, 600)), section("B2", ("Mon", 800, 860))]
    assert rank([one_day, two_days], "gaps")[0].sections[0].id == "A1"
    assert rank([one_day, two_days], "days")[0].sections[0].id == "A2"
