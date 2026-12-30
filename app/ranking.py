"""Filtering sections by the student's constraints, and ranking schedules."""

from collections import defaultdict

from app.models import Constraints, RankedSchedule, Section


def is_allowed(section: Section, constraints: Constraints) -> bool:
    """Return True if every meeting of the section respects the constraints."""
    for meeting in section.meetings:
        if meeting.day in constraints.days_off:
            return False
        if (
            constraints.earliest_start is not None
            and meeting.start < constraints.earliest_start
        ):
            return False
        if constraints.latest_end is not None and meeting.end > constraints.latest_end:
            return False
        if (
            constraints.break_start is not None
            and meeting.start < constraints.break_end
            and constraints.break_start < meeting.end
        ):
            return False
    return True


def summarize(sections: list[Section]) -> RankedSchedule:
    """Work out days on campus and idle time between classes."""
    by_day = defaultdict(list)
    for section in sections:
        for meeting in section.meetings:
            by_day[meeting.day].append(meeting)

    gap_minutes = 0
    for meetings in by_day.values():
        meetings.sort(key=lambda m: m.start)
        for earlier, later in zip(meetings, meetings[1:]):
            gap_minutes += later.start - earlier.end

    return RankedSchedule(
        sections=sections, days_on_campus=len(by_day), gap_minutes=gap_minutes
    )


def rank(schedules: list[list[Section]], sort_by: str = "days") -> list[RankedSchedule]:
    """Best first, by fewest days on campus or by least idle time."""
    summaries = [summarize(sections) for sections in schedules]
    if sort_by == "gaps":
        return sorted(summaries, key=lambda s: (s.gap_minutes, s.days_on_campus))
    return sorted(summaries, key=lambda s: (s.days_on_campus, s.gap_minutes))
