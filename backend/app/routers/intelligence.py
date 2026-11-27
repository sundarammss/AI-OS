"""Risk profile, peer matching, and intervention endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import DashboardSession, Intervention, Student
from app.schemas import (
    AcademicRiskOut,
    InterventionOut,
    PeerMatchResponse,
    RiskProfileOut,
)
from app.rbac import require_dashboard_session, require_role
from app.services.academic_risk import published_risks
from app.services.peer_matching import find_peer_matches

router = APIRouter(prefix="/api/v1/students", tags=["Intelligence"])


# ── Risk Profile ──────────────────────────────────────────────────────

@router.get("/{student_id}/risk-profile", response_model=RiskProfileOut)
async def get_risk_profile(
    student_id: int,
    response: Response,
    db: AsyncSession = Depends(get_db),
    auth: DashboardSession = Depends(require_dashboard_session),
):
    if auth.role != "student" or auth.user_id != student_id:
        raise HTTPException(status_code=403, detail="You can only view your own risk profile.")
    student = await db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")

    risks = await published_risks(db, [student_id])
    response.headers["Cache-Control"] = "no-store"
    return RiskProfileOut(
        student_id=student_id,
        student_name=f"{student.first_name} {student.last_name}",
        risk=risks.get(student_id, AcademicRiskOut()),
    )


# ── Peer Matching ────────────────────────────────────────────────────

@router.get("/{student_id}/peer-matches", response_model=PeerMatchResponse)
async def get_peer_matches(
    student_id: int,
    response: Response,
    db: AsyncSession = Depends(get_db),
    auth: DashboardSession = Depends(require_dashboard_session),
):
    if auth.role != "student" or auth.user_id != student_id:
        raise HTTPException(status_code=403, detail="You can only view your own peer matches.")
    if await db.get(Student, student_id) is None:
        raise HTTPException(status_code=404, detail="Student not found")

    response.headers["Cache-Control"] = "no-store"
    return PeerMatchResponse(student_id=student_id, matches=await find_peer_matches(db, student_id))


# ── Interventions ────────────────────────────────────────────────────

@router.get("/{student_id}/interventions", response_model=list[InterventionOut])
async def get_interventions(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    _role: str = Depends(require_role("student")),
):
    result = await db.execute(
        select(Intervention)
        .where(Intervention.student_id == student_id)
        .order_by(Intervention.created_at.desc())
    )
    return result.scalars().all()
