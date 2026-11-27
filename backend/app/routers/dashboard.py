"""Institutional Intelligence Dashboard endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Admin, CISScore, Course, DashboardSession, Enrollment, Student, Teacher
from app.schemas import (
    AcademicRiskOut,
    CohortRiskRow,
    CourseDifficultyRow,
    DashboardSummary,
    StudyStreakOut,
)
from app.rbac import require_dashboard_session, require_role
from app.services.academic_risk import published_risks
from app.services.streak_service import get_student_streak

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/my-streak", response_model=StudyStreakOut)
async def my_streak(
    auth: dict = Depends(require_role("student")),
    db: AsyncSession = Depends(get_db),
):
    streak = await get_student_streak(db, auth["id"])
    return StudyStreakOut(
        student_id=streak.student_id,
        current_streak=streak.current_streak,
        longest_streak=streak.longest_streak,
        last_activity_date=(streak.last_activity_date.isoformat() if streak.last_activity_date else None),
    )


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(
    response: Response,
    db: AsyncSession = Depends(get_db),
    auth: DashboardSession = Depends(require_dashboard_session),
):
    students_query = select(Student).order_by(Student.id)
    courses_query = select(Course, func.count(Enrollment.id)).outerjoin(Enrollment).group_by(Course.id)
    if auth.role == "advisor":
        teacher = await db.get(Teacher, auth.user_id)
        if not teacher or not teacher.department:
            raise HTTPException(status_code=403, detail="A teacher department is required.")
        students_query = students_query.where(Student.department == teacher.department)
        courses_query = courses_query.where(Course.department == teacher.department)
    elif auth.role != "admin" or await db.get(Admin, auth.user_id) is None:
        raise HTTPException(status_code=403, detail="Teacher or administrator access is required.")

    students = (await db.scalars(students_query)).all()
    student_ids = [student.id for student in students]
    risks = await published_risks(db, student_ids)
    cis_scores = {}
    if student_ids:
        cis_scores = dict((await db.execute(
            select(CISScore.student_id, CISScore.score).where(CISScore.student_id.in_(student_ids))
        )).all())

    cohort_risks = [
        CohortRiskRow(
            student_id=student.id,
            student_name=f"{student.first_name} {student.last_name}",
            department=student.department,
            section=student.section,
            batch=(
                f"{student.batch_start_year}–{student.batch_end_year}"
                if student.batch_start_year and student.batch_end_year else None
            ),
            risk=risks.get(student.id, AcademicRiskOut()),
            cis_score=cis_scores.get(student.id),
        )
        for student in students
    ]

    response.headers["Cache-Control"] = "no-store"
    return DashboardSummary(
        total_students=len(students),
        scored_students=sum(row.risk.status == "scored" for row in cohort_risks),
        cohort_risks=cohort_risks,
        course_heatmap=[
            CourseDifficultyRow(
                course_id=course.id,
                course_code=course.code,
                course_title=course.title,
                department=course.department,
                difficulty_rating=course.difficulty_rating or 0.0,
                enrollment_count=count,
            )
            for course, count in (await db.execute(courses_query)).all()
        ],
    )
