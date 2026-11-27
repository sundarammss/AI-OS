"""Lightweight Role-Based Access Control middleware.

For this first iteration the caller passes a role via the X-User-Role header.
In production this would be extracted from a verified JWT.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Admin, DashboardSession


ROLE_HIERARCHY: dict[str, int] = {
    "student": 1,
    "advisor": 2,
    "admin": 3,
}

_bearer = HTTPBearer(auto_error=False)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def issue_dashboard_token(db: AsyncSession, user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    token = secrets.token_urlsafe(32)
    await db.execute(delete(DashboardSession).where(DashboardSession.expires_at <= now))
    db.add(DashboardSession(
        token_digest=_digest(token),
        user_id=user_id,
        role=role,
        expires_at=now + timedelta(hours=8),
    ))
    await db.commit()
    return token


async def require_dashboard_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> DashboardSession:
    if credentials:
        session = await db.get(DashboardSession, _digest(credentials.credentials))
        if session and session.expires_at.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc):
            return session
    raise HTTPException(
        status_code=401, detail="Sign in again to view academic risk.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def require_account_admin(
    session: DashboardSession = Depends(require_dashboard_session),
    db: AsyncSession = Depends(get_db),
) -> DashboardSession:
    if session.role != "admin" or await db.get(Admin, session.user_id) is None:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return session


def require_role(minimum_role: str):
    """FastAPI dependency that enforces a minimum role level."""

    minimum_level = ROLE_HIERARCHY.get(minimum_role, 0)

    async def _check(
        x_user_role: str = Header(default="student"),
        x_user_id: str = Header(default="0"),
    ):
        caller_level = ROLE_HIERARCHY.get(x_user_role.lower(), 0)
        if caller_level < minimum_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{x_user_role}' lacks permission. Minimum required: '{minimum_role}'.",
            )
        return {"role": x_user_role.lower(), "id": int(x_user_id)}

    return _check
