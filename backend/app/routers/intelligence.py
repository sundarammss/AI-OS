"""Risk-profile, what-if simulator, peer matching, and intervention endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import DashboardSession, Intervention, Student, CISScore
from app.schemas import (
    AcademicRiskOut,
    InterventionOut,
    PeerMatchResponse,
    RiskProfileOut,
    WhatIfRequest,
    WhatIfResponse,
)
from app.ml_engine import (
    peer_synergy_match,
    what_if_projection,
)
from app.rbac import require_dashboard_session, require_role
from app.services.academic_risk import published_risks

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
    cis_score = await db.scalar(select(CISScore.score).where(CISScore.student_id == student_id))
    response.headers["Cache-Control"] = "no-store"
    return RiskProfileOut(
        student_id=student_id,
        student_name=f"{student.first_name} {student.last_name}",
        risk=risks.get(student_id, AcademicRiskOut()),
        cis_score=cis_score,
    )


# ── What-If Simulator ────────────────────────────────────────────────

@router.post("/{student_id}/what-if", response_model=WhatIfResponse)
async def what_if_simulator(
    student_id: int,
    payload: WhatIfRequest,
    db: AsyncSession = Depends(get_db),
    _role: str = Depends(require_role("student")),
):
    student = await db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    result = what_if_projection(
        student_id,
        attendance_change_pct=payload.attendance_change_pct,
        study_hours_change=payload.study_hours_change,
        assignment_completion_change_pct=payload.assignment_completion_change_pct,
        forum_participation_change=payload.forum_participation_change,
    )
    return WhatIfResponse(**result)


# ── Peer Synergy Matchmaking ─────────────────────────────────────────

@router.get("/{student_id}/peer-matches", response_model=PeerMatchResponse)
async def get_peer_matches(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    _role: str = Depends(require_role("student")),
):
    student = await db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Get all other student IDs as candidates
    result = await db.execute(select(Student.id).where(Student.id != student_id))
    candidate_ids = [row[0] for row in result.all()]

    matches = peer_synergy_match(student_id, candidate_ids)

    # Enrich peer names from DB
    for m in matches:
        peer = await db.get(Student, m.peer_id)
        if peer:
            m.peer_name = f"{peer.first_name} {peer.last_name}"

    return PeerMatchResponse(student_id=student_id, matches=matches)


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
