"""Read the latest published, unexpired risk result for each student."""

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.risk_data import DEMO_TERM_PREFIX, LEAD_DAYS
from app.models import AcademicRiskPrediction
from app.schemas import AcademicRiskOut


async def published_risks(db: AsyncSession, student_ids: list[int]) -> dict[int, AcademicRiskOut]:
    if not student_ids:
        return {}

    prediction = AcademicRiskPrediction
    now = datetime.now(timezone.utc)
    ranked = select(
        prediction.id,
        func.row_number().over(
            partition_by=prediction.student_id,
            order_by=(prediction.snapshot_at.desc(), prediction.published_at.desc(), prediction.id.desc()),
        ).label("rank"),
    ).where(
        prediction.student_id.in_(student_ids),
        prediction.expires_at > now,
        prediction.published_at <= now,
    ).subquery()
    rows = await db.scalars(select(prediction).join(ranked, prediction.id == ranked.c.id).where(ranked.c.rank == 1))
    return {
        row.student_id: AcademicRiskOut(
            status="scored" if row.probability is not None else "insufficient_data",
            is_demo=row.term_id.startswith(DEMO_TERM_PREFIX),
            probability=row.probability,
            support_threshold=row.support_threshold,
            exam_date=row.exam_date,
            cutoff_date=row.exam_date - timedelta(days=LEAD_DAYS),
            snapshot_at=row.snapshot_at.replace(tzinfo=timezone.utc),
            contributions=json.loads(row.contributions),
        )
        for row in rows
    }
