"""Suggest classmates using shared course enrollments in the same term."""

from sqlalchemy import and_, distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models import Conversation, Course, Enrollment, PeerBlock, PeerRequest, PeerRequestStatus, Student
from app.schemas import PeerMatch, SharedPeerCourse


async def find_peer_matches(db: AsyncSession, student_id: int) -> list[PeerMatch]:
    peer = aliased(Enrollment)

    def matches_pair(left, right):
        return or_(
            and_(left == student_id, right == peer.student_id),
            and_(right == student_id, left == peer.student_id),
        )

    blocked = select(PeerBlock.id).where(matches_pair(PeerBlock.blocker_id, PeerBlock.blocked_id)).exists()
    requested = select(PeerRequest.id).where(
        matches_pair(PeerRequest.from_student_id, PeerRequest.to_student_id),
        PeerRequest.status.in_((PeerRequestStatus.PENDING, PeerRequestStatus.ACCEPTED)),
    ).exists()
    connected = select(Conversation.id).where(
        matches_pair(Conversation.student_a_id, Conversation.student_b_id),
    ).exists()

    shared = (
        select(peer.student_id.label("peer_id"), Enrollment.course_id, Enrollment.semester)
        .select_from(Enrollment)
        .join(peer, and_(peer.course_id == Enrollment.course_id, peer.semester == Enrollment.semester))
        .where(
            Enrollment.student_id == student_id,
            func.trim(Enrollment.semester) != "",
            peer.student_id != student_id,
            ~blocked,
            ~requested,
            ~connected,
        )
        .distinct()
        .cte("shared_enrollments")
    )
    course_count = func.count(distinct(shared.c.course_id)).label("course_count")
    top_peers = (
        select(shared.c.peer_id, course_count)
        .group_by(shared.c.peer_id)
        .order_by(course_count.desc(), shared.c.peer_id)
        .limit(5)
        .cte("top_peers")
    )
    rows = await db.execute(
        select(Student.id, Student.first_name, Student.last_name, Course.code, Course.title, shared.c.semester)
        .select_from(top_peers)
        .join(Student, Student.id == top_peers.c.peer_id)
        .join(shared, shared.c.peer_id == top_peers.c.peer_id)
        .join(Course, Course.id == shared.c.course_id)
        .order_by(top_peers.c.course_count.desc(), Student.id, Course.code, shared.c.semester)
    )

    matches: dict[int, PeerMatch] = {}
    for peer_id, first_name, last_name, course_code, course_title, semester in rows:
        if peer_id not in matches:
            matches[peer_id] = PeerMatch(peer_id=peer_id, peer_name=f"{first_name} {last_name}", shared_courses=[])
        matches[peer_id].shared_courses.append(
            SharedPeerCourse(course_code=course_code, course_title=course_title, semester=semester)
        )
    return list(matches.values())
