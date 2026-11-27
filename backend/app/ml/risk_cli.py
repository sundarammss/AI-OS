"""Capture verified cohorts, train the classifier, and publish reviewed predictions."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.orm import Session

from app.database import sync_session
from app.ml.risk_data import DEMO_EMAILS, DEMO_TERM_PREFIX, OfficialOutcome, Snapshot, TermRoster, capture_snapshot
from app.ml.risk_model import RiskModel, train
from app.models import AcademicRiskPrediction, Admin, Student, Teacher
from app.security import verify_password
from app.seed import DEMO_ADMINS, DEMO_PASSWORD, DEMO_TEACHERS


def write_new(path: Path, content: str) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(content + "\n")


def publish(db: Session, snapshot: Snapshot, model: RiskModel, now: datetime) -> int:
    if snapshot.term_id.startswith(DEMO_TERM_PREFIX):
        raise ValueError("The demo term prefix is reserved for seeded estimates.")

    for account, demo_accounts in ((Teacher, DEMO_TEACHERS), (Admin, DEMO_ADMINS)):
        hashes = db.scalars(select(account.password_hash).where(
            account.email.in_([entry["email"] for entry in demo_accounts])
        ))
        if any(verify_password(DEMO_PASSWORD, password_hash) for password_hash in hashes):
            raise ValueError("Rotate the seeded teacher and administrator passwords before publishing real scores.")

    ids = [row.student_id for row in snapshot.rows]
    students = dict(db.execute(select(Student.id, Student.email).where(Student.id.in_(ids))).all())
    if len(ids) != len(students) or any(email.casefold() in DEMO_EMAILS for email in students.values()):
        raise ValueError("The snapshot roster contains unknown or demo students.")

    return store_predictions(db, snapshot, model, now)


def store_predictions(db: Session, snapshot: Snapshot, model: RiskModel, now: datetime) -> int:
    expires_at = snapshot.starts_at(snapshot.exam_date)
    if not model.evaluated_through < snapshot.snapshot_at <= now < expires_at:
        raise ValueError("Publish an unexpired cutoff snapshot captured after the model evaluation outcomes were known.")

    rows = []
    for row in snapshot.rows:
        probability, contributions = model.score(row.features)
        rows.append({
            "student_id": row.student_id, "term_id": snapshot.term_id,
            "model_version": model.version, "snapshot_at": snapshot.snapshot_at.astimezone(timezone.utc),
            "expires_at": expires_at, "exam_date": snapshot.exam_date, "published_at": now,
            "support_threshold": model.support_threshold, "probability": probability,
            "contributions": json.dumps(contributions),
        })
    for start in range(0, len(rows), 500):
        statement = insert(AcademicRiskPrediction).values(rows[start:start + 500])
        # Retries preserve the original publication and never make an old version current again.
        db.execute(statement.on_duplicate_key_update(id=AcademicRiskPrediction.id))
    db.commit()
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture")
    capture.add_argument("roster", type=Path)
    capture.add_argument("output", type=Path)
    fit = commands.add_parser("train")
    fit.add_argument("--snapshots", type=Path, nargs="+", required=True)
    fit.add_argument("--outcomes", type=Path, required=True)
    fit.add_argument("--support-threshold", type=float, required=True)
    fit.add_argument("--review-capacity", type=int, required=True)
    fit.add_argument("--model", type=Path, required=True)
    fit.add_argument("--report", type=Path, required=True)
    release = commands.add_parser("publish")
    release.add_argument("snapshot", type=Path)
    release.add_argument("model", type=Path)

    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    try:
        if args.command == "capture":
            roster = TermRoster.model_validate_json(args.roster.read_bytes())
            with sync_session() as db:
                snapshot = capture_snapshot(db, roster, now)
            write_new(args.output, snapshot.model_dump_json(indent=2))
            print(f"Captured {len(snapshot.rows)} roster students.")
        elif args.command == "train":
            if args.model.resolve() == args.report.resolve() or args.model.exists() or args.report.exists():
                raise ValueError("Choose distinct new output files for the model and report.")
            snapshots = [Snapshot.model_validate_json(path.read_bytes()) for path in args.snapshots]
            if any(snapshot.term_id.startswith(DEMO_TERM_PREFIX) for snapshot in snapshots):
                raise ValueError("Train the live model with verified terms only.")
            outcomes = TypeAdapter(list[OfficialOutcome]).validate_json(args.outcomes.read_bytes())
            model, report = train(snapshots, outcomes, args.support_threshold, args.review_capacity, now)
            write_new(args.report, json.dumps(report, indent=2))
            write_new(args.model, model.model_dump_json(indent=2))
            print(f"Trained model {model.version}. Review {args.report} before publishing.")
        else:
            snapshot = Snapshot.model_validate_json(args.snapshot.read_bytes())
            model = RiskModel.model_validate_json(args.model.read_bytes())
            with sync_session() as db:
                count = publish(db, snapshot, model, now)
            print(f"Published or already present for {count} roster students.")
    except (ValueError, OSError, KeyError) as error:
        # Avoid echoing validation input that may include student records.
        from pydantic import ValidationError

        if isinstance(error, ValidationError):
            parser.exit(2, f"{error.title}: {error.error_count()} invalid input field(s).\n")
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
