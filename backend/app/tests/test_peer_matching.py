import asyncio
from unittest.mock import AsyncMock

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.database import Base, get_db
from app.models import Conversation, Course, Enrollment, PeerBlock, PeerRequest, PeerRequestStatus, Student
from app.rbac import issue_dashboard_token
from app.routers import chat, intelligence


def test_peer_matches_rank_shared_courses_and_enforce_session_and_pair_status():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add_all([
                Student(id=id_, first_name=f"Student {id_}", last_name="Test", email=f"student{id_}@example.test")
                for id_ in range(1, 16)
            ])
            session.add_all([
                Course(id=1, code="CS101", title="Introduction to Computer Science"),
                Course(id=2, code="CS201", title="Data Structures"),
            ])
            session.add_all([
                Enrollment(student_id=id_, course_id=1, semester="Fall 2026")
                for id_ in range(1, 14)
            ])
            session.add_all([
                Enrollment(student_id=1, course_id=2, semester="Fall 2026"),
                Enrollment(student_id=3, course_id=2, semester="Fall 2026"),
                Enrollment(student_id=3, course_id=2, semester="Fall 2026"),
                Enrollment(student_id=1, course_id=1, semester="Spring 2026"),
                Enrollment(student_id=6, course_id=1, semester="Spring 2026"),
                Enrollment(student_id=14, course_id=1, semester="Fall 2025"),
                Enrollment(student_id=1, course_id=2, semester=""),
                Enrollment(student_id=15, course_id=2, semester=""),
                PeerBlock(blocker_id=1, blocked_id=7),
                PeerBlock(blocker_id=8, blocked_id=1),
                PeerRequest(from_student_id=1, to_student_id=9, status=PeerRequestStatus.PENDING),
                PeerRequest(from_student_id=10, to_student_id=1, status=PeerRequestStatus.PENDING),
                PeerRequest(from_student_id=1, to_student_id=11, status=PeerRequestStatus.ACCEPTED),
                Conversation(student_a_id=12, student_b_id=1),
                PeerRequest(from_student_id=1, to_student_id=2, status=PeerRequestStatus.REJECTED),
                PeerRequest(from_student_id=2, to_student_id=1, status=PeerRequestStatus.REJECTED),
            ])
            session.commit()

            db = AsyncMock(spec=AsyncSession)
            for name in ("add", "commit", "execute", "get", "refresh", "rollback", "scalar", "scalars"):
                getattr(db, name).side_effect = getattr(session, name)

            async def override_get_db():
                yield db

            app = FastAPI()
            app.include_router(intelligence.router)
            app.include_router(chat.router)
            app.dependency_overrides[get_db] = override_get_db

            async def check_routes():
                student_token = await issue_dashboard_token(db, 1, "student")
                teacher_token = await issue_dashboard_token(db, 1, "advisor")
                headers = {"Authorization": f"Bearer {student_token}", "X-User-Id": "5"}
                teacher = {"Authorization": f"Bearer {teacher_token}"}
                path = "/api/v1/students/1/peer-matches"
                requests = "/api/v1/peer-requests/"
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                    assert (await client.get(path, headers={"X-User-Id": "1"})).status_code == 401
                    assert (await client.get(path, headers=teacher)).status_code == 403
                    assert (await client.get("/api/v1/students/5/peer-matches", headers=headers)).status_code == 403
                    response = await client.get(path, headers=headers)
                    assert response.status_code == 200
                    assert response.headers["Cache-Control"] == "no-store"
                    matches = response.json()["matches"]
                    assert [match["peer_id"] for match in matches] == [3, 2, 4, 5, 6]
                    assert matches[0]["shared_courses"] == [
                        {"course_code": "CS101", "course_title": "Introduction to Computer Science", "semester": "Fall 2026"},
                        {"course_code": "CS201", "course_title": "Data Structures", "semester": "Fall 2026"},
                    ]

                    payload = {"to_student_id": 2}
                    assert (await client.post(requests, json=payload)).status_code == 401
                    assert (await client.post(requests, json=payload, headers=teacher)).status_code == 403
                    sent = await client.post(requests, json=payload, headers=headers)
                    assert sent.status_code == 201
                    assert session.get(PeerRequest, sent.json()["id"]).from_student_id == 1
                    assert (await client.post(requests, json=payload, headers=headers)).status_code == 409
                    refreshed = (await client.get(path, headers=headers)).json()["matches"]
                    assert [match["peer_id"] for match in refreshed] == [3, 4, 5, 6, 13]

            asyncio.run(check_routes())
    finally:
        engine.dispose()
