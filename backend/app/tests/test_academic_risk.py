import asyncio
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.ml.risk_data import Features, OfficialOutcome, Snapshot, SnapshotRow, TermRoster, capture_snapshot
from app.ml.risk_model import RiskModel, train
from app.models import AcademicRiskPrediction, ExamMark, Intervention, RiskScore, Student, Teacher
from app.routers import auth, dashboard, intelligence
from app.security import hash_password


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def test_cutoff_capture_uses_only_available_data(engine):
    now = datetime(2026, 11, 16, 6, tzinfo=timezone.utc)
    roster = TermRoster(
        term_id="2026-fall", starts_on=date(2026, 10, 1), exam_date=date(2026, 11, 30),
        timezone="Asia/Kolkata", student_ids=[1, 2],
    )
    with Session(engine) as db:
        db.add_all([
            Student(id=1, first_name="A", last_name="Student", email="a@example.org"),
            Student(id=2, first_name="B", last_name="Student", email="b@example.org"),
            ExamMark(student_id=1, exam_name="Internal 1", exam_date="2026-10-06", marks=61, created_at=now),
            ExamMark(student_id=1, exam_name="Internal 2", exam_date="2026-11-01", marks=0,
                     created_at=now + timedelta(days=1)),
            ExamMark(student_id=1, exam_name="End Semester", exam_date="2026-11-16", marks=99, created_at=now),
        ])
        db.commit()
        snapshot = capture_snapshot(db, roster, now)
        with pytest.raises(ValueError, match="Live capture"):
            capture_snapshot(db, roster, now + timedelta(days=1))

    features = snapshot.rows[0].features
    assert (features.latest_internal_mark, features.internal_mark_count) == (61, 1)
    assert not snapshot.rows[1].features.has_observations


def test_training_keeps_later_term_out_of_fit_and_assesses_unscored_students():
    snapshots = []
    outcomes = []
    for year in (2024, 2025):
        term_id = str(year)
        final = datetime(year, 11, 20, tzinfo=timezone.utc)
        snapshots.append(Snapshot(
            term_id=term_id, starts_on=date(year, 9, 1), exam_date=final.date(), timezone="UTC",
            snapshot_at=final - timedelta(days=14),
            rows=[
                SnapshotRow(student_id=1, features=Features(latest_internal_mark=20, internal_mark_count=1)),
                SnapshotRow(student_id=2, features=Features(latest_internal_mark=85, internal_mark_count=1)),
                SnapshotRow(student_id=3, features=Features()),
            ],
        ))
        for student_id, mark in ((1, 20), (2, 85), (3, 40)):
            outcomes.append(OfficialOutcome(
                term_id=term_id, student_id=student_id, final_mark=mark, finalized_at=final,
            ))

    model, report = train(snapshots, outcomes, 50, 2, datetime(2026, 1, 1, tzinfo=timezone.utc))
    model = RiskModel.model_validate_json(model.model_dump_json())
    low, high, missing = [model.score(row.features) for row in snapshots[-1].rows]
    assert 0 < high[0] < low[0] < 1
    assert low[1][0]["impact"] > 0 and high[1][0]["impact"] < 0
    assert missing == (None, [])
    assert report["test_term"] == "2025"
    assert report["training_rows"] == 2
    assert report["model"]["recall_at_capacity"] == 0.5

    late_outcomes = [
        row.model_copy(update={"finalized_at": snapshots[-1].snapshot_at + timedelta(days=1)})
        if row.term_id == "2024" else row for row in outcomes
    ]
    with pytest.raises(ValueError, match="both classes"):
        train(snapshots, late_outcomes, 50, 2, datetime(2026, 1, 1, tzinfo=timezone.utc))


class AsyncTestSession:
    def __init__(self, session):
        self.session = session

    async def execute(self, statement):
        return self.session.execute(statement)

    async def scalars(self, statement):
        return self.session.scalars(statement)

    async def scalar(self, statement):
        return self.session.scalar(statement)

    async def get(self, *args):
        return self.session.get(*args)

    async def commit(self):
        self.session.commit()

    async def delete(self, value):
        self.session.delete(value)

    def add(self, value):
        self.session.add(value)


def test_student_and_teacher_read_the_same_scoped_prediction(engine):
    now = datetime.now(timezone.utc)
    password = "test-password"
    with Session(engine) as db:
        hashed = hash_password(password)
        db.add_all([
            Student(id=id_, first_name="Test", last_name="Student", email=f"student{id_}@example.org",
                    department=dept, password_hash=hashed)
            for id_, dept in [(1, "Physics"), (2, "Math"), (3, "Physics"), (4, "Physics")]
        ])
        db.add(Teacher(first_name="Test", last_name="Teacher", email="teacher@example.org",
                       department="Physics", password_hash=hashed))
        for id_, probability, version, age, days_until_exam in [
            (1, 0.64, "current", 0, 2), (1, 0.91, "old", 1, 2),
            (3, None, "current", 0, 2), (4, 0.72, "expired", 1, -1),
        ]:
            expires = now + timedelta(days=days_until_exam)
            db.add(AcademicRiskPrediction(
                student_id=id_, term_id="current", model_version=version,
                snapshot_at=now - timedelta(days=14), published_at=now - timedelta(hours=age),
                expires_at=expires, exam_date=expires.date(), support_threshold=50,
                probability=probability, contributions="[]",
            ))
        db.commit()

    async def test_db():
        with Session(engine) as db:
            yield AsyncTestSession(db)

    app = FastAPI()
    for router in (auth.router, dashboard.router, intelligence.router):
        app.include_router(router)
    app.dependency_overrides[get_db] = test_db

    async def check_routes():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            async def sign_in(email, portal):
                response = await client.post("/api/v1/auth/login", json={"email": email, "password": password, "portal": portal})
                assert response.status_code == 200
                return {"Authorization": f"Bearer {response.json()['access_token']}"}

            student = await sign_in("student1@example.org", "student")
            teacher = await sign_in("teacher@example.org", "staff")
            student_path = "/api/v1/students/1/risk-profile"
            staff_path = "/api/v1/dashboard/summary"
            assert (await client.get(student_path)).status_code == 401
            assert (await client.get(staff_path, headers=student)).status_code == 403
            assert (await client.get("/api/v1/students/2/risk-profile", headers=student)).status_code == 403
            result = await client.get(student_path, headers=student)
            assert result.headers["Cache-Control"] == "no-store"
            risk = result.json()["risk"]
            assert risk["probability"] == 0.64
            cohort = (await client.get(staff_path, headers=teacher)).json()
            assert cohort["scored_students"] == 1
            risks = {row["student_id"]: row["risk"] for row in cohort["cohort_risks"]}
            assert set(risks) == {1, 3, 4}
            assert risks[1] == risk
            assert risks[3]["status"] == "insufficient_data"
            assert risks[4]["status"] == "unavailable"
            assert (await client.post("/api/v1/auth/logout", headers=student)).status_code == 204
            assert (await client.get(student_path, headers=student)).status_code == 401

    asyncio.run(check_routes())

    with Session(engine) as db:
        assert db.scalar(select(func.count(RiskScore.id))) == 0
        assert db.scalar(select(func.count(Intervention.id))) == 0
