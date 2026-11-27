"""Seed and publish End Semester risk estimates for the local demo accounts."""

from datetime import datetime, timedelta, timezone
from random import Random
from statistics import mean
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import sync_session
from app.ml.risk_cli import store_predictions
from app.ml.risk_data import (
    DEMO_EMAILS, DEMO_TERM_PREFIX, LEAD_DAYS, Features, OfficialOutcome, Snapshot,
    SnapshotRow, TermRoster, capture_snapshot,
)
from app.ml.risk_model import train
from app.models import ExamMark, Student

DEMO_TIMEZONE = "Asia/Kolkata"
SUPPORT_THRESHOLD = 50
TERM_DAYS = 28


def practice_marks(random: Random, baseline: int) -> list[int]:
    return [min(100, max(0, baseline + random.randint(-12, 12))) for _ in range(3)]


def historical_examples(roster: TermRoster) -> tuple[list[Snapshot], list[OfficialOutcome]]:
    snapshots = []
    outcomes = []
    for index, days_ago in enumerate((180, 90)):
        random = Random(2026 + index)
        exam_date = roster.exam_date - timedelta(days=days_ago)
        cutoff = exam_date - timedelta(days=LEAD_DAYS)
        term_id = f"{DEMO_TERM_PREFIX}{exam_date}"
        rows = []
        for student_id in range(1, 49):
            baseline = random.randint(28, 88)
            marks = practice_marks(random, baseline)
            rows.append(SnapshotRow(student_id=student_id, features=Features(
                latest_internal_mark=marks[-1], mean_internal_mark=mean(marks),
                internal_mark_count=len(marks), internal_mark_change=marks[-1] - marks[-2],
            )))
            outcomes.append(OfficialOutcome(
                term_id=term_id, student_id=student_id,
                final_mark=min(100, max(0, baseline + random.randint(-18, 18))),
                finalized_at=roster.starts_at(exam_date + timedelta(days=1)),
            ))
        snapshots.append(Snapshot(
            term_id=term_id, starts_on=cutoff - timedelta(days=TERM_DAYS), exam_date=exam_date,
            timezone=roster.timezone, snapshot_at=roster.starts_at(cutoff), rows=rows,
        ))
    return snapshots, outcomes


def seed_marks(db: Session, roster: TermRoster, students: list[Student]) -> int:
    existing = {
        (student_id, name.strip().casefold())
        for student_id, name in db.execute(select(ExamMark.student_id, ExamMark.exam_name).where(
            ExamMark.student_id.in_(roster.student_ids),
            ExamMark.exam_date >= roster.starts_on.isoformat(),
            ExamMark.exam_date <= roster.cutoff_date.isoformat(),
        ))
    }
    added = 0
    for index, student in enumerate(students):
        marks = practice_marks(Random(student.email.casefold()), 33 + index % 6 * 10)
        for number, (days_before_cutoff, mark) in enumerate(zip((21, 14, 7), marks, strict=True), start=1):
            exam_name = f"Internal {number}"
            if (student.id, exam_name.casefold()) in existing:
                continue
            exam_date = roster.cutoff_date - timedelta(days=days_before_cutoff)
            db.add(ExamMark(
                student_id=student.id, exam_name=exam_name, marks=mark,
                exam_date=exam_date.isoformat(), created_at=roster.starts_at(exam_date),
            ))
            added += 1
    db.flush()
    return added


def main() -> None:
    now = datetime.now(timezone.utc)
    today = now.astimezone(ZoneInfo(DEMO_TIMEZONE)).date()
    with sync_session() as db:
        students = list(db.scalars(
            select(Student).where(Student.email.in_(DEMO_EMAILS)).order_by(Student.email).with_for_update()
        ))
        if not students:
            raise SystemExit("Start the local backend to create the demo accounts first.")
        roster = TermRoster(
            term_id=f"{DEMO_TERM_PREFIX}{today}", starts_on=today - timedelta(days=TERM_DAYS),
            exam_date=today + timedelta(days=LEAD_DAYS), timezone=DEMO_TIMEZONE,
            student_ids=[student.id for student in students],
        )
        added = seed_marks(db, roster, students)
        snapshot = capture_snapshot(db, roster, roster.starts_at(today), demo=True)
        if any(not row.features.internal_mark_count for row in snapshot.rows):
            raise SystemExit("A demo student has no unambiguous internal mark at the cutoff.")
        history, outcomes = historical_examples(roster)
        model, _ = train(history, outcomes, SUPPORT_THRESHOLD, 12, now)
        # Match the normal publisher's retry key when the demo is run again on the same day.
        model.version = str(uuid5(NAMESPACE_URL, f"ai-os/demo-internal-marks-v1/{roster.term_id}"))
        published = store_predictions(db, snapshot, model, now)
    print(f"Added {added} demo internal marks. Model estimates available for {published} demo students.")


if __name__ == "__main__":
    main()
