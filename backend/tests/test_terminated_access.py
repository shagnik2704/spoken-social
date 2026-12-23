import os
import sys
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.course import ENROLMENT_TERMINATED, Course, UserCourse
from models.tutorial import Tutorial, UserTutorial
from models.user import User
from services.jwt import create_access_token
from services.leaderboard import Scope, get_leaderboard
from services.swayam import reconcile_swayam_progress

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _learner(db, name: str, course_id: str, *, status: str = "in_progress", enrollment_id: str | None = None, xp: int = 0):
    user = User(id=uuid.uuid4(), username=name, email=f"{name}@test.com", role="student", xp_total=xp, level=1)
    db.add(user)
    await db.flush()
    db.add(UserCourse(user_id=user.id, course_id=course_id, status=status, swayam_enrollment_id=enrollment_id, progress_percent=40))
    return user


async def _course_with_tutorial(db, course_id: str) -> Tutorial:
    db.add(Course(id=course_id, title=course_id, ui_layout="learner_pack"))
    await db.flush()
    tutorial = Tutorial(id=uuid.uuid4(), course_id=course_id, tutorial_number=1, title="T1", xp_reward=25)
    db.add(tutorial)
    await db.flush()
    return tutorial


def _roster(*rows):
    token = MagicMock(status_code=200)
    token.json.return_value = {"access_token": "tok", "expires_in": 600}
    page = MagicMock(status_code=200)
    page.json.return_value = {"enrollments": list(rows)}
    return token, page


async def _reconcile(db, *rows):
    token, page = _roster(*rows)
    with patch("services.swayam.SWAYAM_M2M_CLIENT_ID", "id"), \
         patch("services.swayam.SWAYAM_M2M_CLIENT_SECRET", "secret"), \
         patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=token), \
         patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=page), \
         patch("services.swayam.SwayamM2MClient.push_progress", new_callable=AsyncMock, return_value=True) as push, \
         patch("services.swayam.SwayamM2MClient.confirm_completion", new_callable=AsyncMock, return_value=True) as complete:
        return await reconcile_swayam_progress(db), push, complete


async def _status(db, user_id, course_id) -> str:
    db.expire_all()
    return await db.scalar(select(UserCourse.status).filter_by(user_id=user_id, course_id=course_id))


async def test_reconcile_marks_terminated_and_pushes_nothing(db):
    await _course_with_tutorial(db, "term_course")
    user = await _learner(db, "term_user", "term_course", enrollment_id="ENR_T1")
    await db.commit()

    res, push, complete = await _reconcile(db, {"enrollmentId": "ENR_T1", "status": "TERMINATED", "progressPercent": 40})

    assert res["terminated"] == 1
    assert await _status(db, user.id, "term_course") == ENROLMENT_TERMINATED
    push.assert_not_awaited()
    complete.assert_not_awaited()

    res, _, _ = await _reconcile(db, {"enrollmentId": "ENR_T1", "status": "TERMINATED", "progressPercent": 40})
    assert res["terminated"] == 0


async def test_reconcile_reopens_when_swayam_no_longer_terminated(db):
    await _course_with_tutorial(db, "reopen_course")
    user = await _learner(db, "reopen_user", "reopen_course", status=ENROLMENT_TERMINATED, enrollment_id="ENR_R1")
    await db.commit()

    res, _, _ = await _reconcile(db, {"enrollmentId": "ENR_R1", "status": "IN_PROGRESS", "progressPercent": 40})

    assert res["reopened"] == 1
    assert await _status(db, user.id, "reopen_course") == "in_progress"


async def test_terminated_learner_is_blocked_from_course_endpoints(client, db):
    tutorial = await _course_with_tutorial(db, "blocked_course")
    user = await _learner(db, "blocked_user", "blocked_course", status=ENROLMENT_TERMINATED)
    await db.commit()
    headers = {"Authorization": f"Bearer {create_access_token(user_id=str(user.id), effective_role='student')}"}

    for method, url in (
        ("get", "/api/learner-pack/course/blocked_course/overview"),
        ("get", f"/api/learner-pack/tutorials/{tutorial.id}"),
        ("post", f"/api/learner-pack/tutorials/{tutorial.id}/video-watched"),
        ("get", "/api/learner-pack/habit-logs/blocked_course"),
    ):
        res = await getattr(client, method)(url, headers=headers)
        assert res.status_code == 403, (url, res.text)
        assert res.json()["detail"] == "Your access to this course has ended."

    user_id = user.id
    db.expire_all()
    assert (await db.execute(select(UserTutorial).filter_by(user_id=user_id))).first() is None


async def test_open_learner_still_has_access(client, db):
    await _course_with_tutorial(db, "open_course")
    user = await _learner(db, "open_user", "open_course")
    await db.commit()
    headers = {"Authorization": f"Bearer {create_access_token(user_id=str(user.id), effective_role='student')}"}

    res = await client.get("/api/learner-pack/course/open_course/overview", headers=headers)
    assert res.status_code == 200, res.text


async def test_leaderboard_hides_terminated_learners(db):
    tutorial = await _course_with_tutorial(db, "board_course")
    kept = await _learner(db, "kept_user", "board_course", xp=50)
    gone = await _learner(db, "gone_user", "board_course", status=ENROLMENT_TERMINATED, xp=90)
    for user in (kept, gone):
        db.add(UserTutorial(user_id=user.id, tutorial_id=tutorial.id, status="completed", xp_earned=user.xp_total))
    await db.commit()

    for scope, scope_id in ((Scope.GLOBAL, None), (Scope.COURSE, "board_course")):
        board = await get_leaderboard(db, scope=scope, scope_id=scope_id)
        names = [entry["username"] for entry in board["entries"]]
        assert "kept_user" in names and "gone_user" not in names, (scope, names)


async def test_leaderboard_keeps_learner_with_another_open_course(db):
    await _course_with_tutorial(db, "ended_course")
    await _course_with_tutorial(db, "other_course")
    user = await _learner(db, "multi_user", "ended_course", status=ENROLMENT_TERMINATED, xp=30)
    db.add(UserCourse(user_id=user.id, course_id="other_course", status="in_progress"))
    await db.commit()

    board = await get_leaderboard(db, scope=Scope.GLOBAL)
    assert "multi_user" in [entry["username"] for entry in board["entries"]]
