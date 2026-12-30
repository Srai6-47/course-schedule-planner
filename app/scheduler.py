"""The core scheduling algorithm.

Run `pytest tests/test_scheduler.py` as you work. The tests are in the same
order as the two functions below.
"""

from app.models import Section


def sections_conflict(a: Section, b: Section) -> bool:
    """Return True if the two sections have meetings that overlap.

    Meetings overlap when they share a day and some span of time. Back-to-back
    meetings (one ends at 600, the other starts at 600) do NOT conflict.
    A section with no meetings never conflicts with anything.
    """
    # TODO(step 1): compare every meeting of `a` with every meeting of `b`.
    raise NotImplementedError("sections_conflict is not written yet")


def generate_schedules(
    options: list[list[Section]], limit: int
) -> list[list[Section]]:
    """Return every conflict-free schedule, stopping once `limit` are found.

    `options` has one inner list per course, holding that course's sections.
    A schedule takes exactly one section from each course, in the same order
    as `options`. If any course has no sections, there are no schedules.

    Example: with options [[A1, A2], [B1]], where A1 conflicts with B1, the
    result is [[A2, B1]].
    """
    # TODO(step 2): use backtracking. Build a schedule one course at a time:
    #   - If you have picked a section for every course, save a COPY of the picks.
    #   - Otherwise try each section of the next course. Skip it if it conflicts
    #     with something already picked. If not, pick it, recurse, then un-pick it.
    #   - Stop everything once `limit` schedules are saved.
    raise NotImplementedError("generate_schedules is not written yet")
