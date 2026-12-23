import uuid

from fastapi import HTTPException, status
from sqlalchemy import exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User, UserCourse
from models.course import ENROLMENT_TERMINATED

COURSE_ACCESS_ENDED = "Your access to this course has ended."

enrolment_open = UserCourse.status != ENROLMENT_TERMINATED


def has_open_enrolment(course_id: str | None = None):
    """Students who still have access: no terminated enrolment in this course, or,
    across all courses, not every enrolment terminated."""
    terminated = exists().where(UserCourse.user_id == User.id, UserCourse.status == ENROLMENT_TERMINATED)
    if course_id is not None:
        return ~terminated.where(UserCourse.course_id == course_id)
    still_open = exists().where(UserCourse.user_id == User.id, enrolment_open)
    return or_(~terminated, still_open)


async def ensure_course_access(db: AsyncSession, user_id: uuid.UUID, course_id: str | None) -> None:
    if not course_id:
        return
    enrolment_status = await db.scalar(
        select(UserCourse.status).filter_by(user_id=user_id, course_id=course_id)
    )
    if enrolment_status == ENROLMENT_TERMINATED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=COURSE_ACCESS_ENDED)
