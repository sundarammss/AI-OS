"""Point-in-time academic risk features from the verified term roster."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from math import isfinite
from statistics import mean
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Assignment, AssignmentSubmission, Attendance, AttendanceStatus, ExamMark, QuizAttempt, Student
from app.seed import DEMO_STUDENTS

LEAD_DAYS = 14
WINDOW_DAYS = 28
INTERNAL_EXAMS = {"internal 1", "internal 2", "internal 3"}
DEMO_EMAILS = {student["email"].casefold() for student in DEMO_STUDENTS}
DEMO_TERM_PREFIX = "demo-risk-"

Mark = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
Rate = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
Count = Annotated[int, Field(ge=0)]
StudentId = Annotated[int, Field(gt=0)]


class Term(BaseModel):
    model_config = ConfigDict(extra="forbid")

    term_id: str = Field(min_length=1, max_length=80)
    starts_on: date
    exam_date: date
    timezone: str

    @property
    def cutoff_date(self) -> date:
        return self.exam_date - timedelta(days=LEAD_DAYS)

    def starts_at(self, day: date) -> datetime:
        return datetime.combine(day, time.min, ZoneInfo(self.timezone)).astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_schedule(self):
        ZoneInfo(self.timezone)
        if self.starts_on > self.cutoff_date:
            raise ValueError("The term must start by the prediction cutoff.")
        return self


class TermRoster(Term):
    student_ids: list[StudentId] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_students(self):
        if len(self.student_ids) != len(set(self.student_ids)):
            raise ValueError("Roster student IDs must be unique.")
        return self


class Features(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latest_internal_mark: Mark | None = None
    mean_internal_mark: Mark | None = None
    internal_mark_count: Count = 0
    internal_mark_change: Annotated[float, Field(ge=-100, le=100)] | None = None
    attendance_share: Rate | None = None
    attendance_count: Count = 0
    assignments_due: Count = 0
    on_time_share: Rate | None = None
    outstanding_share: Rate | None = None
    mean_quiz_score: Mark | None = None
    quiz_count: Count = 0

    @property
    def has_observations(self) -> bool:
        return bool(self.internal_mark_count or self.attendance_count or self.assignments_due or self.quiz_count)


class SnapshotRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_id: StudentId
    features: Features


class Snapshot(Term):
    snapshot_at: AwareDatetime
    rows: list[SnapshotRow] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_snapshot(self):
        if self.snapshot_at.astimezone(ZoneInfo(self.timezone)).date() != self.cutoff_date:
            raise ValueError("Capture must occur 14 calendar days before the exam.")
        if len(self.rows) != len({row.student_id for row in self.rows}):
            raise ValueError("Snapshot student IDs must be unique.")
        return self


class OfficialOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    term_id: str
    student_id: StudentId
    final_mark: Mark
    finalized_at: AwareDatetime


def utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)


def valid_mark(value: float | None) -> bool:
    return value is not None and isfinite(value) and 0 <= value <= 100


def share(count: int, total: int) -> float | None:
    return count / total if total else None


def capture_snapshot(db: Session, roster: TermRoster, now: datetime, *, demo: bool = False) -> Snapshot:
    local_day = now.astimezone(ZoneInfo(roster.timezone)).date()
    if local_day != roster.cutoff_date:
        raise ValueError(f"Live capture is only available on {roster.cutoff_date} ({roster.timezone}).")

    student_ids = roster.student_ids
    students = db.scalars(select(Student).where(Student.id.in_(student_ids))).all()
    if len(students) != len(student_ids):
        raise ValueError("Roster contains unknown student IDs.")
    if demo and (not roster.term_id.startswith(DEMO_TERM_PREFIX) or not all(
        student.email.casefold() in DEMO_EMAILS for student in students
    )):
        raise ValueError("Demo capture requires a demo term and seeded demo students.")
    if not demo and any(student.email.casefold() in DEMO_EMAILS for student in students):
        raise ValueError("Remove demo accounts from the verified roster before capture.")

    since = max(roster.starts_on, local_day - timedelta(days=WINDOW_DAYS))
    since_at = roster.starts_at(since)

    internal = defaultdict(list)
    marks = db.scalars(select(ExamMark).where(
        ExamMark.student_id.in_(student_ids), ExamMark.created_at <= now,
        ExamMark.exam_date >= roster.starts_on.isoformat(), ExamMark.exam_date <= local_day.isoformat(),
    ).order_by(ExamMark.exam_date, ExamMark.id))
    for mark in marks:
        if mark.exam_name.strip().casefold() in INTERNAL_EXAMS and valid_mark(mark.marks):
            internal[mark.student_id].append(mark)
    # Repeated records under the same assessment name are ambiguous.
    for student_id, entries in internal.items():
        names = [entry.exam_name.strip().casefold() for entry in entries]
        internal[student_id] = [
            entry.marks for entry, name in zip(entries, names) if names.count(name) == 1
        ]

    attendance = defaultdict(list)
    records = db.scalars(select(Attendance).where(
        Attendance.student_id.in_(student_ids), Attendance.created_at <= now,
        Attendance.date >= since.isoformat(), Attendance.date <= local_day.isoformat(),
    ))
    for record in records:
        attendance[record.student_id].append(record.status)

    quizzes = defaultdict(dict)
    attempts = db.scalars(select(QuizAttempt).where(
        QuizAttempt.student_id.in_(student_ids), QuizAttempt.total_questions > 0,
        QuizAttempt.completed_at >= since_at, QuizAttempt.completed_at <= now,
    ).order_by(QuizAttempt.completed_at, QuizAttempt.id))
    for attempt in attempts:
        if valid_mark(attempt.score):
            quizzes[attempt.student_id].setdefault(attempt.quiz_id, attempt.score)

    assignments = db.scalars(select(Assignment).where(
        Assignment.department.in_({student.department for student in students if student.department}),
        Assignment.created_at <= now, Assignment.due_date >= since.isoformat(),
        Assignment.due_date < local_day.isoformat(),
    )).all()
    by_cohort = defaultdict(list)
    deadlines = {}
    for assignment in assignments:
        try:
            deadlines[assignment.id] = roster.starts_at(date.fromisoformat(assignment.due_date) + timedelta(days=1))
        except ValueError:
            continue
        cohort = (assignment.department, assignment.batch_start_year, assignment.batch_end_year, assignment.section)
        by_cohort[cohort].append(assignment.id)

    submissions = {}
    if deadlines:
        records = db.scalars(select(AssignmentSubmission).where(
            AssignmentSubmission.student_id.in_(student_ids),
            AssignmentSubmission.assignment_id.in_(deadlines),
            AssignmentSubmission.submitted_at <= now,
        ).order_by(AssignmentSubmission.submitted_at, AssignmentSubmission.id))
        for submission in records:
            submissions.setdefault((submission.student_id, submission.assignment_id), utc(submission.submitted_at))

    rows = []
    for student in sorted(students, key=lambda item: item.id):
        marks = internal[student.id]
        statuses = attendance[student.id]
        scores = quizzes[student.id].values()
        cohort = (student.department, student.batch_start_year, student.batch_end_year)
        due = by_cohort[(*cohort, None)]
        if student.section is not None:
            due = due + by_cohort[(*cohort, student.section)]
        submitted = [(submissions.get((student.id, assignment_id)), deadlines[assignment_id]) for assignment_id in due]
        features = Features(
            latest_internal_mark=marks[-1] if marks else None,
            mean_internal_mark=mean(marks) if marks else None,
            internal_mark_count=len(marks),
            internal_mark_change=marks[-1] - marks[-2] if len(marks) > 1 else None,
            attendance_share=share(statuses.count(AttendanceStatus.PRESENT), len(statuses)),
            attendance_count=len(statuses),
            assignments_due=len(due),
            on_time_share=share(sum(at is not None and at < deadline for at, deadline in submitted), len(due)),
            outstanding_share=share(sum(at is None for at, _ in submitted), len(due)),
            mean_quiz_score=mean(scores) if scores else None,
            quiz_count=len(scores),
        )
        rows.append(SnapshotRow(student_id=student.id, features=features))
    return Snapshot(**roster.model_dump(exclude={"student_ids"}), snapshot_at=now, rows=rows)
