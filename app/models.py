"""Data types shared by the database, scheduler and API.

Times are minutes after midnight (9:30 AM is 570), so comparing two times is
just comparing two integers.
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Day = Literal["Mon", "Tue", "Wed", "Thu", "Fri"]
Term = Literal["Fall", "Spring"]

MINUTES_PER_DAY = 24 * 60


class Meeting(BaseModel):
    day: Day
    start: int = Field(ge=0, le=MINUTES_PER_DAY)
    end: int = Field(ge=0, le=MINUTES_PER_DAY)

    @model_validator(mode="after")
    def ends_after_it_starts(self) -> "Meeting":
        if self.end <= self.start:
            raise ValueError("a meeting must end after it starts")
        return self


class Section(BaseModel):
    id: str
    course_code: str
    instructor: str
    meetings: list[Meeting]  # empty for an asynchronous online section


class Course(BaseModel):
    code: str
    title: str
    terms: list[Term]  # semesters the course usually runs in


class Constraints(BaseModel):
    """Hard limits: a section that breaks any of these is never offered."""

    earliest_start: int | None = Field(default=None, ge=0, le=MINUTES_PER_DAY)
    latest_end: int | None = Field(default=None, ge=0, le=MINUTES_PER_DAY)
    days_off: list[Day] = []
    break_start: int | None = Field(default=None, ge=0, le=MINUTES_PER_DAY)
    break_end: int | None = Field(default=None, ge=0, le=MINUTES_PER_DAY)

    @model_validator(mode="after")
    def break_is_complete(self) -> "Constraints":
        if (self.break_start is None) != (self.break_end is None):
            raise ValueError("a break needs both a start and an end")
        if self.break_start is not None and self.break_end <= self.break_start:
            raise ValueError("a break must end after it starts")
        return self


class ScheduleRequest(BaseModel):
    term: Term
    course_codes: list[str] = Field(min_length=1, max_length=8)
    constraints: Constraints = Constraints()
    custom_sections: list[Section] = Field(default=[], max_length=100)
    sort_by: Literal["days", "gaps"] = "days"

    @field_validator("course_codes")
    @classmethod
    def no_duplicates(cls, codes: list[str]) -> list[str]:
        if len(set(codes)) != len(codes):
            raise ValueError("each course can only be listed once")
        return codes


class RankedSchedule(BaseModel):
    sections: list[Section]
    days_on_campus: int
    gap_minutes: int


class ScheduleResponse(BaseModel):
    schedules: list[RankedSchedule]
    total_found: int
    truncated: bool  # True if the search stopped early at its limit
    blocked_courses: list[str]  # courses with no section that fits the constraints
