"""The core scheduling algorithm: a backtracking search over course sections."""

from app.models import Section


def sections_conflict(a: Section, b: Section) -> bool:
    """Return True if the two sections have meetings that overlap.

    Back-to-back meetings (one ends at 600, the other starts at 600) do not
    conflict. A section with no meetings never conflicts with anything.
    """
    for x in a.meetings:
        for y in b.meetings:
            # Two ranges miss each other only if one ends before the other
            # starts. They overlap when neither of those is true.
            if x.day == y.day and x.start < y.end and y.start < x.end:
                return True
    return False


def generate_schedules(
    options: list[list[Section]], limit: int
) -> list[list[Section]]:
    """Return every conflict-free schedule, stopping once `limit` are found.

    `options` has one inner list per course, holding that course's sections.
    A schedule takes exactly one section from each course, in the same order
    as `options`. If any course has no sections, there are no schedules.

    Schedules are built one course at a time. A section that conflicts with an
    earlier pick is skipped at once, which rules out every combination that
    contains both without ever building them.
    """
    schedules: list[list[Section]] = []
    picked: list[Section] = []

    def search(course_index: int) -> None:
        if course_index == len(options):
            schedules.append(picked.copy())  # copy: `picked` keeps changing
            return
        for section in options[course_index]:
            if len(schedules) >= limit:
                return
            if any(sections_conflict(section, other) for other in picked):
                continue
            picked.append(section)
            search(course_index + 1)
            picked.pop()

    search(0)
    return schedules
