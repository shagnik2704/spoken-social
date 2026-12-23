# ============================================================
# Learner Pack Routes — SWAYAM Plus Modular Course System
# ============================================================
# Provides endpoints for:
# 1. Course overview with weekly breakdown & learner pack progress
# 2. Detailed tutorial content (Reading, Notebook activity, Reflection prompt, Quiz)
# 3. Reading completion handler
# 4. Student reflection submissions (with automated XP & assignment_done flag)
# 5. Interactive 5-question Quiz submissions & explanations (with automated XP & practiced flag)
# 6. Multi-day Habit Log check-ins (Emotion, Belief, Empathy, Breathing, Portfolio)
# ============================================================

import os
import io
import re
import uuid
from datetime import datetime, timezone, date
from typing import Optional, Dict, Any, List
try:
    from PIL import Image
except ImportError:
    Image = None

from fastapi import APIRouter, HTTPException, Depends, status, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload

from database import get_db
from dependencies import get_current_user
from models import User, Course, Tutorial, UserTutorial
from models.learner_pack import (
    TutorialContent,
    QuizQuestion,
    UserReflection,
    UserQuizAttempt,
    UserHabitLogCheckin,
    CourseAssessment,
    UserAssessmentSubmission,
)
from models.xp_event import XPEvent
from services.xp import XP_MAP, recompute_tutorial_xp, recalc_level
from services.access import ensure_course_access
from services.swayam import sync_course_progress_and_swayam

router = APIRouter(prefix="/api/learner-pack", tags=["learner_pack"])


# ------------------------------------------------------------
# Pydantic Schemas
# ------------------------------------------------------------

class ReflectionSubmitRequest(BaseModel):
    reflection_text: str = Field(..., min_length=1, description="Personal reflection")


class TerminalSubmitRequest(BaseModel):
    commands_output: str = Field(
        ...,
        min_length=5,
        max_length=20000,
        description="Terminal commands and output pasted as text (max 20,000 characters)"
    )


# Day 0 holds a log's end-of-log reflection; days 1.. are the dated check-ins.
REFLECTION_DAY = 0
MAX_LOG_DAYS = 31


class QuizSubmitRequest(BaseModel):
    answers: Dict[str, str] = Field(..., description="Mapping of question_number (as string) to selected option (e.g. {'1': 'A', '2': 'C'})")


class HabitLogCheckinRequest(BaseModel):
    course_id: str
    log_type: str = Field(..., description="emotion | belief | empathy | breathing | portfolio")
    day_number: int = Field(..., ge=1, le=MAX_LOG_DAYS, description="Day number of the log")
    checkin_date: date


class HabitLogReflectionRequest(BaseModel):
    course_id: str
    log_type: str = Field(..., description="emotion | belief | empathy | breathing | portfolio")
    text: str = Field(..., max_length=20000)


# ------------------------------------------------------------
# Helper: Normalize Quiz Options
# ------------------------------------------------------------

def normalize_quiz_options(raw_options) -> list[dict]:
    """Ensures options are always returned as [{'id': 'A', 'text': '...'}, ...]."""
    if not raw_options:
        return []
    if isinstance(raw_options, dict):
        return [{"id": k, "text": str(v)} for k, v in sorted(raw_options.items())]
    if isinstance(raw_options, list):
        normalized = []
        for opt in raw_options:
            if isinstance(opt, dict) and "id" in opt and "text" in opt:
                normalized.append(opt)
            elif isinstance(opt, dict):
                for k, v in opt.items():
                    normalized.append({"id": k, "text": str(v)})
            elif isinstance(opt, str):
                normalized.append({"id": opt, "text": opt})
        return normalized
    return []


# ------------------------------------------------------------
# Helper: Get or Create UserTutorial
# ------------------------------------------------------------

async def _get_or_create_user_tutorial(db: AsyncSession, user_id: uuid.UUID, tutorial_id: uuid.UUID) -> UserTutorial:
    await ensure_course_access(db, user_id, await db.scalar(select(Tutorial.course_id).filter_by(id=tutorial_id)))
    result = await db.execute(
        select(UserTutorial)
        .options(selectinload(UserTutorial.tutorial))
        .filter_by(user_id=user_id, tutorial_id=tutorial_id)
    )
    ut = result.scalars().first()
    if not ut:
        ut = UserTutorial(
            user_id=user_id,
            tutorial_id=tutorial_id,
            status="not_started",
            watched=False,
            practiced=False,
            assignment_done=False,
            forum_asked=False,
            forum_answered=False,
            reading_done=False,
            xp_earned=0,
        )
        db.add(ut)
        await db.flush()
        # Reload with relationship
        result = await db.execute(
            select(UserTutorial)
            .options(selectinload(UserTutorial.tutorial))
            .filter_by(user_id=user_id, tutorial_id=tutorial_id)
        )
        ut = result.scalars().first()
    return ut


async def _check_and_mark_tutorial_completed_if_no_quiz(db: AsyncSession, ut: UserTutorial, tut_uuid: uuid.UUID) -> None:
    """If a tutorial has no quiz questions (e.g. Linux setup Tutorials 1 & 2),
    completing its assignment or lab reflection marks the tutorial completed
    without setting `practiced=True` (which is reserved for quiz/practice XP)."""
    q_res = await db.execute(select(func.count(QuizQuestion.id)).filter_by(tutorial_id=tut_uuid))
    has_quiz = (q_res.scalar() or 0) > 0
    if not has_quiz:
        ut.status = "completed"
        if not ut.completed_at:
            ut.completed_at = datetime.now(timezone.utc)


# ------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------

MATERIAL_FIELDS = {
    "codeFilesUrl": "code_files_url",
    "instructionSheetUrl": "instruction_sheet_url",
    "installationSheetUrl": "installation_sheet_url",
}

XP_REWARD_API_KEYS = {
    "watched": "watched",
    "activity_done": "activityDone",
    "assignment_done": "assignmentDone",
    "practiced": "practiced",
    "forum_asked": "forumAsked",
    "forum_answered": "forumAnswered",
}


def _course_wide_materials(tutorials: list[Tutorial]) -> dict[str, str | None]:
    """A material counts as course-wide only when every tutorial that has one points at the same file."""
    materials: dict[str, str | None] = {}
    for key, attr in MATERIAL_FIELDS.items():
        urls = set()
        for tut in tutorials:
            content = tut.learner_pack_content[0] if tut.learner_pack_content else None
            url = (getattr(content, attr, None) if content else None) or getattr(tut, attr, None)
            if url:
                urls.add(url)
        materials[key] = urls.pop() if len(urls) == 1 else None
    return materials


@router.get("/course/{course_id}/overview")
async def get_course_overview(
    course_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns high-level structure of a Learner Pack course grouped by week,
    including completion status, reflection status, and quiz scores.
    """
    await ensure_course_access(db, user.id, course_id)
    # 1. Fetch course
    c_res = await db.execute(select(Course).filter_by(id=course_id))
    course = c_res.scalars().first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # 2. Fetch all tutorials for this course
    t_res = await db.execute(
        select(Tutorial)
        .options(selectinload(Tutorial.learner_pack_content))
        .filter_by(course_id=course_id)
        .order_by(Tutorial.tutorial_number)
    )
    tutorials = t_res.scalars().all()
    tut_ids = [t.id for t in tutorials]

    # 3. Fetch user tutorials
    ut_res = await db.execute(
        select(UserTutorial).filter(
            UserTutorial.user_id == user.id,
            UserTutorial.tutorial_id.in_(tut_ids) if tut_ids else False
        )
    )
    user_tuts = {ut.tutorial_id: ut for ut in ut_res.scalars().all()}

    # 4. Fetch user reflections
    ref_res = await db.execute(
        select(UserReflection).filter(
            UserReflection.user_id == user.id,
            UserReflection.tutorial_id.in_(tut_ids) if tut_ids else False
        )
    )
    user_refs = {r.tutorial_id: r for r in ref_res.scalars().all()}

    # 5. Fetch user quiz attempts
    qa_res = await db.execute(
        select(UserQuizAttempt).filter(
            UserQuizAttempt.user_id == user.id,
            UserQuizAttempt.tutorial_id.in_(tut_ids) if tut_ids else False
        )
    )
    user_quizzes = {q.tutorial_id: q for q in qa_res.scalars().all()}

    # 6. Build response
    tutorial_list = []
    for tut in tutorials:
        ut = user_tuts.get(tut.id)
        ref = user_refs.get(tut.id)
        quiz = user_quizzes.get(tut.id)
        content = tut.learner_pack_content[0] if tut.learner_pack_content else None

        tutorial_list.append({
            "id": str(tut.id),
            "number": tut.tutorial_number,
            "title": tut.title,
            "week": content.week_number if content else 1,
            "hasContent": content is not None,
            "readingTitle": content.reading_title if content else None,
            "readingTimeMinutes": content.reading_time_minutes if content else 15,
            "videoUrl": (content.video_url if content and content.video_url else tut.video_url),
            "videoPosterUrl": (content.video_poster_url if content and content.video_poster_url else tut.video_poster_url),
            "hasVideo": bool((content and content.video_url) or tut.video_url),
            "hasCodeFiles": bool((content and content.code_files_url) or tut.code_files_url),
            "hasInstructionSheet": bool((content and content.instruction_sheet_url) or tut.instruction_sheet_url),
            "hasAssignment": bool((content and (content.assignment_url or content.assignment_instructions)) or tut.assignment_url or tut.assignment_instructions),
            "userProgress": {
                "watched": ut.watched if ut else False,
                "readingCompleted": bool(ut.reading_done) if ut else False,
                "reflectionSubmitted": ref is not None or (ut.activity_done if ut else False),
                "reflectionWordCount": ref.word_count if ref else 0,
                "assignmentDone": bool(ut.assignment_done) if ut else False,
                "activityDone": bool(ut.activity_done) if ut else False,
                "practiced": bool(ut.practiced) if ut else False,
                "quizPassed": quiz.passed if quiz else (ut.practiced if ut else False),
                "quizScore": quiz.score if quiz else None,
                "status": ut.status if ut else "not_started",
                "xpEarned": ut.xp_earned if ut else 0,
            }
        })

    return {
        "courseId": course.id,
        "title": course.title,
        "uiLayout": course.ui_layout,
        "forumCategory": course.forum_category,
        "xpRewards": {api_key: XP_MAP[column] for column, api_key in XP_REWARD_API_KEYS.items()},
        "totalWeeks": 12,
        "guide": course.guide,
        "tutorials": tutorial_list,
        "habitMilestones": (course.guide or {}).get("logs", []),
        "materials": _course_wide_materials(tutorials),
        "assessments": await _assessment_summaries(db, course_id, user.id),
    }


@router.get("/tutorials/{tutorial_id}")
async def get_tutorial_content(
    tutorial_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns full learner pack content for a specific tutorial,
    including reading markdown, Try It activity prompt, reflection prompt,
    and 5 quiz questions. Correct answers and explanations are only included
    if the student has already submitted a quiz attempt.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    # Fetch tutorial
    t_res = await db.execute(
        select(Tutorial)
        .options(selectinload(Tutorial.course))
        .filter_by(id=tut_uuid)
    )
    tutorial = t_res.scalars().first()
    if not tutorial:
        raise HTTPException(status_code=404, detail="Tutorial not found")
    await ensure_course_access(db, user.id, tutorial.course_id)

    # Fetch learner pack content
    c_res = await db.execute(select(TutorialContent).filter_by(tutorial_id=tut_uuid))
    content = c_res.scalars().first()

    # Fetch quiz questions
    q_res = await db.execute(
        select(QuizQuestion)
        .filter_by(tutorial_id=tut_uuid)
        .order_by(QuizQuestion.question_number)
    )
    quiz_questions = q_res.scalars().all()

    # Fetch user progress
    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)

    # Fetch user reflection
    ref_res = await db.execute(select(UserReflection).filter_by(user_id=user.id, tutorial_id=tut_uuid))
    user_reflection = ref_res.scalars().first()

    # Fetch user quiz attempt
    qa_res = await db.execute(select(UserQuizAttempt).filter_by(user_id=user.id, tutorial_id=tut_uuid))
    user_attempt = qa_res.scalars().first()

    # Format questions: withhold correct_option & explanation unless attempted
    has_attempted_quiz = user_attempt is not None
    formatted_questions = []
    for q in quiz_questions:
        q_data = {
            "id": str(q.id),
            "questionNumber": q.question_number,
            "questionText": q.question_text,
            "options": normalize_quiz_options(q.options),
        }
        if has_attempted_quiz:
            q_data["correctOption"] = q.correct_option
            q_data["explanation"] = q.explanation
            if user_attempt and str(q.question_number) in user_attempt.submitted_answers:
                q_data["selectedOption"] = user_attempt.submitted_answers[str(q.question_number)]
        formatted_questions.append(q_data)

    return {
        "tutorialId": str(tutorial.id),
        "tutorialNumber": tutorial.tutorial_number,
        "title": tutorial.title,
        "courseId": tutorial.course_id,
        "forumCategory": tutorial.course.forum_category if tutorial.course else None,
        "videoUrl": (content.video_url if content and content.video_url else tutorial.video_url),
        "videoPosterUrl": (content.video_poster_url if content and content.video_poster_url else tutorial.video_poster_url),
        "videoPageUrl": tutorial.video_page_url,
        "videoDurationSeconds": content.video_duration_seconds if content else None,
        "codeFilesUrl": (content.code_files_url if content and content.code_files_url else tutorial.code_files_url),
        "instructionSheetUrl": (content.instruction_sheet_url if content and content.instruction_sheet_url else tutorial.instruction_sheet_url),
        "installationSheetUrl": (content.installation_sheet_url if content and content.installation_sheet_url else tutorial.installation_sheet_url),
        "assignmentUrl": (content.assignment_url if content and content.assignment_url else tutorial.assignment_url),
        "assignmentInstructions": (content.assignment_instructions if content and content.assignment_instructions else tutorial.assignment_instructions),
        "content": {
            "weekNumber": content.week_number if content else 1,
            "readingTitle": content.reading_title if content else f"Reading for {tutorial.title}",
            "readingMarkdown": content.reading_markdown if content else "Reading content coming soon.",
            "readingTimeMinutes": content.reading_time_minutes if content else 15,
            "tryItInstructions": content.try_it_instructions if content else "Complete the notebook activity as instructed in the video.",
            "reflectionPrompt": content.reflection_prompt if content else "Write 3-5 sentences reflecting on this tutorial.",
            "reflectionMinSentences": content.reflection_min_sentences if content else 3,
            "keyTerms": content.key_terms if content else [],
            "readMore": content.read_more if content else [],
            "assignmentInstructions": (content.assignment_instructions if content and content.assignment_instructions else tutorial.assignment_instructions),
        } if content else None,
        "quiz": {
            "hasAttempted": has_attempted_quiz,
            "score": user_attempt.score if user_attempt else None,
            "totalQuestions": len(quiz_questions),
            "passed": user_attempt.passed if user_attempt else False,
            "submittedAt": user_attempt.submitted_at.isoformat() if user_attempt else None,
            "questions": formatted_questions,
        },
        "userReflection": {
            "reflectionText": user_reflection.reflection_text,
            "submissionType": getattr(user_reflection, "submission_type", "reflection") or "reflection",
            "imageUrl": getattr(user_reflection, "image_url", None),
            "wordCount": user_reflection.word_count,
            "submittedAt": user_reflection.submitted_at.isoformat(),
        } if user_reflection else None,
        "userTutorial": ut.to_api_dict(),
    }


@router.post("/tutorials/{tutorial_id}/video-watched")
async def mark_video_watched(
    tutorial_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Marks the in-app video as watched (`watched=True`) and awards 10 XP.
    Leaves `reading_done` untouched so watching the video does not auto-complete Reading notes.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    xp_gained = 0
    if not ut.watched:
        ut.watched = True
        xp_gained = recompute_tutorial_xp(ut)
        if xp_gained != 0:
            user.xp_total += xp_gained
            db.add(XPEvent(
                user_id=user.id,
                source_type="tutorial_completion",
                source_id=str(tut_uuid),
                xp_delta=xp_gained,
                course_id=ut.tutorial.course_id if ut.tutorial else None,
            ))
            recalc_level(user)
        if ut.tutorial and ut.tutorial.course_id:
            await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)
        await db.commit()

    return {"success": True, "userTutorial": ut.to_api_dict(), "xpGained": xp_gained}


@router.post("/tutorials/{tutorial_id}/reading-complete")
async def mark_reading_complete(
    tutorial_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Marks the reading notes as completed (`reading_done=True`).
    For courses without an embedded video (e.g. Personality Dev), also marks `watched=True`
    to award the 10 lesson XP. For courses with video (e.g. Linux), keeps `watched` independent.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    content = (await db.execute(select(TutorialContent).filter_by(tutorial_id=tut_uuid))).scalars().first()
    has_embedded_video = bool(
        (content and content.video_url) or (ut.tutorial and ut.tutorial.video_url)
    )

    xp_gained = 0
    changed = False
    if not ut.reading_done:
        ut.reading_done = True
        changed = True
    if not has_embedded_video and not ut.watched:
        ut.watched = True
        changed = True
        xp_gained = recompute_tutorial_xp(ut)
        if xp_gained != 0:
            user.xp_total += xp_gained
            db.add(XPEvent(
                user_id=user.id,
                source_type="tutorial_completion",
                source_id=str(tut_uuid),
                xp_delta=xp_gained,
                course_id=ut.tutorial.course_id if ut.tutorial else None,
            ))
            recalc_level(user)

    if changed:
        if ut.tutorial and ut.tutorial.course_id:
            await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)
        await db.commit()

    return {"success": True, "userTutorial": ut.to_api_dict(), "xpGained": xp_gained}


@router.post("/tutorials/{tutorial_id}/activity-complete")
async def mark_activity_complete(
    tutorial_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Marks the private notebook exercise as completed (activity_done = True)
    and awards its XP if not already awarded.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    xp_gained = 0
    if not ut.activity_done:
        ut.activity_done = True
        xp_gained = recompute_tutorial_xp(ut)
        if xp_gained != 0:
            user.xp_total += xp_gained
            db.add(XPEvent(
                user_id=user.id,
                source_type="activity_completion",
                source_id=str(tut_uuid),
                xp_delta=xp_gained,
                course_id=ut.tutorial.course_id if ut.tutorial else None,
            ))
            recalc_level(user)
        if ut.tutorial and ut.tutorial.course_id:
            await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)
        await db.commit()

    return {"success": True, "userTutorial": ut.to_api_dict(), "xpGained": xp_gained}


@router.post("/tutorials/{tutorial_id}/assignment-complete")
async def mark_assignment_complete(
    tutorial_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Marks the official tutorial assignment as completed (assignment_done = True)
    and awards 5 XP if not already awarded.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    xp_gained = 0
    if not ut.assignment_done:
        ut.assignment_done = True
        await _check_and_mark_tutorial_completed_if_no_quiz(db, ut, tut_uuid)
        xp_gained = recompute_tutorial_xp(ut)
        if xp_gained != 0:
            user.xp_total += xp_gained
            db.add(XPEvent(
                user_id=user.id,
                source_type="assignment_completion",
                source_id=str(tut_uuid),
                xp_delta=xp_gained,
                course_id=ut.tutorial.course_id if ut.tutorial else None,
            ))
            recalc_level(user)
        if ut.tutorial and ut.tutorial.course_id:
            await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)
        await db.commit()

    return {"success": True, "userTutorial": ut.to_api_dict(), "xpGained": xp_gained}


# Courses whose practice task is one action: pasting the output also marks the task done.
PRACTICE_SUBMISSION_COURSES = {"being-creative-with-ai", "interactive-ai-tools", "deep-learning-frameworks"}


@router.post("/tutorials/{tutorial_id}/reflection")
async def submit_reflection(
    tutorial_id: str,
    body: ReflectionSubmitRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Saves student's 3-5 sentence reflection, sets assignment_done = True,
    and awards XP accordingly.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    # Reflection validation
    text = body.reflection_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Please enter your reflection before submitting.")
    words = len(text.split())

    # 1. Upsert UserReflection
    ref_res = await db.execute(
        select(UserReflection).filter_by(user_id=user.id, tutorial_id=tut_uuid)
    )
    user_ref = ref_res.scalars().first()
    if user_ref:
        user_ref.reflection_text = text
        user_ref.submission_type = "reflection"
        user_ref.image_url = None
        user_ref.word_count = words
        user_ref.submitted_at = datetime.now(timezone.utc)
    else:
        user_ref = UserReflection(
            id=uuid.uuid4(),
            user_id=user.id,
            tutorial_id=tut_uuid,
            reflection_text=text,
            word_count=words,
            submitted_at=datetime.now(timezone.utc),
        )
        db.add(user_ref)

    # 2. Update UserTutorial -> assignment_done = True
    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    ut.assignment_done = True
    if ut.tutorial and ut.tutorial.course_id in PRACTICE_SUBMISSION_COURSES:
        ut.activity_done = True
    await _check_and_mark_tutorial_completed_if_no_quiz(db, ut, tut_uuid)

    # Recompute XP
    xp_gained = recompute_tutorial_xp(ut)
    if xp_gained != 0:
        user.xp_total += xp_gained
        db.add(XPEvent(
            user_id=user.id,
            source_type="learner_pack_reflection",
            source_id=str(tut_uuid),
            xp_delta=xp_gained,
            course_id=ut.tutorial.course_id if ut.tutorial else None,
        ))
        recalc_level(user)

    if ut.tutorial and ut.tutorial.course_id:
        await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)

    await db.commit()

    return {
        "success": True,
        "reflection": {
            "reflectionText": user_ref.reflection_text,
            "wordCount": user_ref.word_count,
            "submittedAt": user_ref.submitted_at.isoformat(),
        },
        "userTutorial": ut.to_api_dict(),
        "xpGained": xp_gained,
    }


@router.post("/tutorials/{tutorial_id}/terminal-submission")
async def submit_terminal_output(
    tutorial_id: str,
    body: TerminalSubmitRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Saves student's terminal commands and output submission for a hands-on technical lab.
    Validates maximum 20,000 characters to protect DB storage, marks assignment_done = True,
    awards XP, and syncs course progress.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    raw_text = body.commands_output.strip().replace("\x00", "")
    if len(raw_text) < 5:
        raise HTTPException(status_code=400, detail="Please paste your terminal commands and output before submitting.")
    if len(raw_text) > 20000:
        raise HTTPException(
            status_code=400,
            detail="Terminal submission exceeds the maximum limit of 20,000 characters (approx. 300-400 lines). Please paste only the relevant commands and their output."
        )

    words = len(raw_text.split())

    # Upsert UserReflection with submission_type='terminal'
    ref_res = await db.execute(select(UserReflection).filter_by(user_id=user.id, tutorial_id=tut_uuid))
    user_ref = ref_res.scalars().first()
    if user_ref:
        user_ref.reflection_text = raw_text
        user_ref.submission_type = "terminal"
        user_ref.image_url = None
        user_ref.word_count = words
        user_ref.submitted_at = datetime.now(timezone.utc)
    else:
        user_ref = UserReflection(
            id=uuid.uuid4(),
            user_id=user.id,
            tutorial_id=tut_uuid,
            submission_type="terminal",
            reflection_text=raw_text,
            image_url=None,
            word_count=words,
            submitted_at=datetime.now(timezone.utc),
        )
        db.add(user_ref)

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    ut.assignment_done = True
    await _check_and_mark_tutorial_completed_if_no_quiz(db, ut, tut_uuid)

    xp_gained = recompute_tutorial_xp(ut)
    if xp_gained != 0:
        user.xp_total += xp_gained
        db.add(XPEvent(
            user_id=user.id,
            source_type="learner_pack_terminal",
            source_id=str(tut_uuid),
            xp_delta=xp_gained,
            course_id=ut.tutorial.course_id if ut.tutorial else None,
        ))
        recalc_level(user)

    if ut.tutorial and ut.tutorial.course_id:
        await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)

    await db.commit()

    return {
        "success": True,
        "submission": {
            "submissionType": "terminal",
            "reflectionText": user_ref.reflection_text,
            "wordCount": user_ref.word_count,
            "submittedAt": user_ref.submitted_at.isoformat(),
        },
        "userTutorial": ut.to_api_dict(),
        "xpGained": xp_gained,
    }


async def _save_screenshot_file(file: UploadFile) -> str:
    """Validate and save a PNG/JPEG/WEBP screenshot upload, returning its relative URL."""
    allowed_exts = {".png", ".jpg", ".jpeg", ".webp"}
    original_ext = os.path.splitext(file.filename or "")[1].lower()
    if original_ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{original_ext}'. Please upload an image (.png, .jpg, .jpeg, or .webp)."
        )

    MAX_SIZE = 5 * 1024 * 1024
    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds the 5 MB limit. Please resize or take a standard resolution screenshot."
        )
    if len(content) < 100:
        raise HTTPException(status_code=400, detail="Uploaded file is empty or corrupted.")

    if Image is not None:
        try:
            img = Image.open(io.BytesIO(content))
            img.verify()
            img_format = (img.format or "").lower()
            if img_format not in ("png", "jpeg", "webp"):
                raise ValueError(f"Unsupported format: {img_format}")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid or corrupted image file: {exc}")
    else:
        is_png = content.startswith(b'\x89PNG\r\n\x1a\n')
        is_jpeg = content.startswith(b'\xff\xd8\xff')
        is_webp = content.startswith(b'RIFF') and b'WEBP' in content[:16]
        if not (is_png or is_jpeg or is_webp):
            raise HTTPException(status_code=400, detail="Invalid or unsupported image file format.")

    uploads_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", "screenshots")
    os.makedirs(uploads_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{original_ext}"
    dest_path = os.path.join(uploads_dir, filename)
    with open(dest_path, "wb") as f:
        f.write(content)

    return f"/uploads/screenshots/{filename}"


@router.post("/tutorials/{tutorial_id}/practice-submission")
async def submit_practice_work(
    tutorial_id: str,
    reflection_text: str = Form(...),
    file: Optional[UploadFile] = File(None),
    remove_image: bool = Form(False),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Saves practice task text (code, commands, outputs, prompts) together with an
    optional screenshot upload. Marks activity_done and assignment_done cleanly.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    text = reflection_text.replace("\x00", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Please enter your code or output before submitting.")
    if len(text) > ASSESSMENT_TEXT_MAX:
        raise HTTPException(status_code=400, detail="Submission exceeds the 20,000 character limit.")
    if GEMINI_KEY_PATTERN.search(text):
        raise HTTPException(status_code=400, detail=API_KEY_MESSAGE)

    new_image_url = await _save_screenshot_file(file) if (file is not None and file.filename) else None
    words = len(text.split())

    ref_res = await db.execute(select(UserReflection).filter_by(user_id=user.id, tutorial_id=tut_uuid))
    user_ref = ref_res.scalars().first()
    if user_ref:
        user_ref.reflection_text = text
        user_ref.submission_type = "practice"
        if new_image_url:
            user_ref.image_url = new_image_url
        elif remove_image:
            user_ref.image_url = None
        user_ref.word_count = words
        user_ref.submitted_at = datetime.now(timezone.utc)
    else:
        user_ref = UserReflection(
            id=uuid.uuid4(),
            user_id=user.id,
            tutorial_id=tut_uuid,
            submission_type="practice",
            reflection_text=text,
            image_url=new_image_url,
            word_count=words,
            submitted_at=datetime.now(timezone.utc),
        )
        db.add(user_ref)

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    ut.assignment_done = True
    if ut.tutorial and ut.tutorial.course_id in PRACTICE_SUBMISSION_COURSES:
        ut.activity_done = True
    await _check_and_mark_tutorial_completed_if_no_quiz(db, ut, tut_uuid)

    xp_gained = recompute_tutorial_xp(ut)
    if xp_gained != 0:
        user.xp_total += xp_gained
        db.add(XPEvent(
            user_id=user.id,
            source_type="learner_pack_practice",
            source_id=str(tut_uuid),
            xp_delta=xp_gained,
            course_id=ut.tutorial.course_id if ut.tutorial else None,
        ))
        recalc_level(user)

    if ut.tutorial and ut.tutorial.course_id:
        await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)

    await db.commit()

    return {
        "success": True,
        "reflection": {
            "reflectionText": user_ref.reflection_text,
            "submissionType": user_ref.submission_type,
            "imageUrl": user_ref.image_url,
            "wordCount": user_ref.word_count,
            "submittedAt": user_ref.submitted_at.isoformat(),
        },
        "userTutorial": ut.to_api_dict(),
        "xpGained": xp_gained,
    }


@router.post("/tutorials/{tutorial_id}/screenshot-submission")
async def submit_screenshot(
    tutorial_id: str,
    file: UploadFile = File(...),
    notes: Optional[str] = Form(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Accepts and verifies a screenshot image upload (VirtualBox / Ubuntu installation setup).
    Strictly validates MIME type (PNG, JPEG, WEBP) and size (max 5 MB).
    Saves to /uploads/screenshots/{uuid}.{ext} and marks assignment_done = True.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    image_rel_url = await _save_screenshot_file(file)
    caption = (notes or f"Setup screenshot ({file.filename})").strip()[:500]

    # 5. Upsert UserReflection
    ref_res = await db.execute(select(UserReflection).filter_by(user_id=user.id, tutorial_id=tut_uuid))
    user_ref = ref_res.scalars().first()
    if user_ref:
        user_ref.reflection_text = caption
        user_ref.submission_type = "screenshot"
        user_ref.image_url = image_rel_url
        user_ref.word_count = len(caption.split())
        user_ref.submitted_at = datetime.now(timezone.utc)
    else:
        user_ref = UserReflection(
            id=uuid.uuid4(),
            user_id=user.id,
            tutorial_id=tut_uuid,
            submission_type="screenshot",
            reflection_text=caption,
            image_url=image_rel_url,
            word_count=len(caption.split()),
            submitted_at=datetime.now(timezone.utc),
        )
        db.add(user_ref)

    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    ut.assignment_done = True
    await _check_and_mark_tutorial_completed_if_no_quiz(db, ut, tut_uuid)

    xp_gained = recompute_tutorial_xp(ut)
    if xp_gained != 0:
        user.xp_total += xp_gained
        db.add(XPEvent(
            user_id=user.id,
            source_type="learner_pack_screenshot",
            source_id=str(tut_uuid),
            xp_delta=xp_gained,
            course_id=ut.tutorial.course_id if ut.tutorial else None,
        ))
        recalc_level(user)

    if ut.tutorial and ut.tutorial.course_id:
        await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)

    await db.commit()

    return {
        "success": True,
        "submission": {
            "submissionType": "screenshot",
            "imageUrl": image_rel_url,
            "reflectionText": user_ref.reflection_text,
            "submittedAt": user_ref.submitted_at.isoformat(),
        },
        "userTutorial": ut.to_api_dict(),
        "xpGained": xp_gained,
    }


@router.post("/tutorials/{tutorial_id}/quiz")
async def submit_quiz(
    tutorial_id: str,
    body: QuizSubmitRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Evaluates 5 submitted answers against QuizQuestions, calculates score,
    marks practiced = True and status = 'completed' if passed,
    and returns full questions with explanations.
    """
    try:
        tut_uuid = uuid.UUID(tutorial_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid tutorial ID")

    # Fetch all quiz questions for tutorial
    q_res = await db.execute(
        select(QuizQuestion)
        .filter_by(tutorial_id=tut_uuid)
        .order_by(QuizQuestion.question_number)
    )
    questions = q_res.scalars().all()
    if not questions:
        raise HTTPException(status_code=404, detail="No quiz questions found for this tutorial")

    # Score calculation
    correct_count = 0
    results = []
    for q in questions:
        key = str(q.question_number)
        selected = body.answers.get(key, "").strip().upper()
        is_correct = (selected == q.correct_option.strip().upper())
        if is_correct:
            correct_count += 1

        results.append({
            "id": str(q.id),
            "questionNumber": q.question_number,
            "questionText": q.question_text,
            "options": normalize_quiz_options(q.options),
            "selectedOption": selected,
            "correctOption": q.correct_option,
            "isCorrect": is_correct,
            "explanation": q.explanation,
        })

    passed = correct_count >= 3  # Pass mark: 3 out of 5 (60%)

    # Upsert UserQuizAttempt
    qa_res = await db.execute(select(UserQuizAttempt).filter_by(user_id=user.id, tutorial_id=tut_uuid))
    attempt = qa_res.scalars().first()
    if attempt:
        attempt.score = correct_count
        attempt.total_questions = len(questions)
        attempt.submitted_answers = body.answers
        attempt.passed = passed
        attempt.submitted_at = datetime.now(timezone.utc)
    else:
        attempt = UserQuizAttempt(
            id=uuid.uuid4(),
            user_id=user.id,
            tutorial_id=tut_uuid,
            score=correct_count,
            total_questions=len(questions),
            submitted_answers=body.answers,
            passed=passed,
            submitted_at=datetime.now(timezone.utc),
        )
        db.add(attempt)

    # Update UserTutorial -> practiced = True, status = "completed"
    ut = await _get_or_create_user_tutorial(db, user.id, tut_uuid)
    if passed or attempt.score > 0:
        ut.practiced = True
        ut.status = "completed"
        if not ut.completed_at:
            ut.completed_at = datetime.now(timezone.utc)

    xp_gained = recompute_tutorial_xp(ut)
    if xp_gained != 0:
        user.xp_total += xp_gained
        db.add(XPEvent(
            user_id=user.id,
            source_type="learner_pack_quiz",
            source_id=str(tut_uuid),
            xp_delta=xp_gained,
            course_id=ut.tutorial.course_id if ut.tutorial else None,
        ))
        recalc_level(user)

    if ut.tutorial and ut.tutorial.course_id:
        await sync_course_progress_and_swayam(db, user.id, ut.tutorial.course_id)

    await db.commit()

    return {
        "score": correct_count,
        "totalQuestions": len(questions),
        "passed": passed,
        "results": results,
        "userTutorial": ut.to_api_dict(),
        "xpGained": xp_gained,
    }


DEFAULT_LOG_TYPES = ("emotion", "belief", "empathy", "breathing", "portfolio")


async def _course_logs(db: AsyncSession, course_id: str) -> dict[str, dict]:
    course = await db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return {log["logType"]: log for log in (course.guide or {}).get("logs", [])}


def _checkin_dict(c: UserHabitLogCheckin) -> dict:
    return {
        "id": str(c.id),
        "dayNumber": c.day_number,
        "checkinDate": c.checkin_date.isoformat(),
    }


@router.get("/habit-logs/{course_id}")
async def get_habit_logs(
    course_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Dated check-ins and end-of-log reflections for each log in the course."""
    await ensure_course_access(db, user.id, course_id)
    res = await db.execute(
        select(UserHabitLogCheckin)
        .filter_by(user_id=user.id, course_id=course_id)
        .order_by(UserHabitLogCheckin.day_number)
    )
    logs: Dict[str, list] = {log_type: [] for log_type in DEFAULT_LOG_TYPES}
    reflections: Dict[str, dict] = {}
    for c in res.scalars().all():
        if c.day_number == REFLECTION_DAY:
            reflections[c.log_type] = {
                "text": c.summary_reflection or "",
                "submittedAt": c.summary_submitted_at.isoformat() if c.summary_submitted_at else None,
            }
        else:
            logs.setdefault(c.log_type, []).append(_checkin_dict(c))

    return {"courseId": course_id, "logs": logs, "reflections": reflections}


@router.post("/habit-logs/checkin")
async def record_habit_checkin(
    body: HabitLogCheckinRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Records the day a learner wrote in a log. Each day of a log needs its own date."""
    await ensure_course_access(db, user.id, body.course_id)
    course_logs = await _course_logs(db, body.course_id)
    if body.log_type not in (course_logs or DEFAULT_LOG_TYPES):
        raise HTTPException(status_code=400, detail="This course has no such log.")
    days = (course_logs.get(body.log_type) or {}).get("days")
    if days and body.day_number > days:
        raise HTTPException(status_code=400, detail=f"This log has {days} days.")

    res = await db.execute(
        select(UserHabitLogCheckin).filter(
            UserHabitLogCheckin.user_id == user.id,
            UserHabitLogCheckin.course_id == body.course_id,
            UserHabitLogCheckin.log_type == body.log_type,
            UserHabitLogCheckin.day_number != REFLECTION_DAY,
        )
    )
    existing = res.scalars().all()
    same_day = next((c for c in existing if c.day_number == body.day_number), None)
    if same_day:
        return {"success": True, "checkin": {**_checkin_dict(same_day), "logType": same_day.log_type}}
    if any(c.checkin_date == body.checkin_date for c in existing):
        raise HTTPException(status_code=409, detail="You have already ticked a day of this log today.")

    checkin = UserHabitLogCheckin(
        id=uuid.uuid4(),
        user_id=user.id,
        course_id=body.course_id,
        log_type=body.log_type,
        day_number=body.day_number,
        checkin_date=body.checkin_date,
    )
    db.add(checkin)
    await db.commit()
    return {"success": True, "checkin": {**_checkin_dict(checkin), "logType": checkin.log_type}}


@router.post("/habit-logs/reflection")
async def submit_habit_reflection(
    body: HabitLogReflectionRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Saves (or replaces) the end-of-log reflection for one log."""
    await ensure_course_access(db, user.id, body.course_id)
    log = (await _course_logs(db, body.course_id)).get(body.log_type)
    if not log or not log.get("reflection"):
        raise HTTPException(status_code=400, detail="This log has no reflection.")
    text = body.text.strip()
    min_words = log["reflection"].get("minWords", 0)
    if len(text.split()) < min_words:
        raise HTTPException(status_code=400, detail=f"Write at least {min_words} words.")

    res = await db.execute(
        select(UserHabitLogCheckin).filter_by(
            user_id=user.id, course_id=body.course_id, log_type=body.log_type, day_number=REFLECTION_DAY
        )
    )
    row = res.scalars().first()
    now = datetime.now(timezone.utc)
    if not row:
        row = UserHabitLogCheckin(
            id=uuid.uuid4(),
            user_id=user.id,
            course_id=body.course_id,
            log_type=body.log_type,
            day_number=REFLECTION_DAY,
            checkin_date=now.date(),
        )
        db.add(row)
    row.summary_reflection = text
    row.summary_submitted_at = now
    await db.commit()
    return {"success": True, "reflection": {"text": text, "submittedAt": now.isoformat()}}


# ------------------------------------------------------------
# Course assessments (labs and capstone)
# ------------------------------------------------------------

ASSESSMENT_TEXT_MIN = 20
ASSESSMENT_TEXT_MAX = 20000
ASSESSMENT_FILE_MAX_BYTES = 10 * 1024 * 1024
ASSESSMENT_TEXT_EXTS = {".csv", ".txt", ".py", ".ipynb", ".md"}
ASSESSMENT_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
ASSESSMENT_FILE_EXTS = ASSESSMENT_TEXT_EXTS | ASSESSMENT_IMAGE_EXTS | {".pdf"}
GEMINI_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
API_KEY_MESSAGE = "Your submission contains what looks like a Gemini API key. Remove it and submit again: keys are passwords."


def _submission_summary(submission: Optional[UserAssessmentSubmission]) -> Optional[dict]:
    if not submission:
        return None
    return {
        "status": submission.status,
        "submittedAt": submission.submitted_at.isoformat() if submission.submitted_at else None,
        "score": submission.score,
        "feedback": submission.feedback,
        "reviewedAt": submission.reviewed_at.isoformat() if submission.reviewed_at else None,
    }


def _assessment_summary(assessment: CourseAssessment, submission: Optional[UserAssessmentSubmission]) -> dict:
    return {
        "id": str(assessment.id),
        "key": assessment.key,
        "kind": assessment.kind,
        "number": assessment.number,
        "title": assessment.title,
        "weekDue": assessment.week_due,
        "covers": assessment.covers,
        "submission": _submission_summary(submission),
    }


async def _assessment_summaries(db: AsyncSession, course_id: str, user_id: uuid.UUID) -> list[dict]:
    a_res = await db.execute(
        select(CourseAssessment).filter_by(course_id=course_id).order_by(CourseAssessment.display_order)
    )
    assessments = a_res.scalars().all()
    if not assessments:
        return []
    s_res = await db.execute(
        select(UserAssessmentSubmission).filter(
            UserAssessmentSubmission.user_id == user_id,
            UserAssessmentSubmission.assessment_id.in_([a.id for a in assessments]),
        )
    )
    submissions = {s.assessment_id: s for s in s_res.scalars().all()}
    return [_assessment_summary(a, submissions.get(a.id)) for a in assessments]


async def _load_assessment(db: AsyncSession, course_id: str, key: str) -> CourseAssessment:
    res = await db.execute(select(CourseAssessment).filter_by(course_id=course_id, key=key))
    assessment = res.scalars().first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return assessment


def _assessment_detail(assessment: CourseAssessment, submission: Optional[UserAssessmentSubmission]) -> dict:
    detail = _assessment_summary(assessment, submission)
    detail["instructionsMarkdown"] = assessment.instructions_markdown
    if submission:
        detail["submission"].update({
            "text": submission.submission_text,
            "linkUrl": submission.link_url,
            "fileUrl": submission.file_url,
            "fileName": submission.file_name,
        })
    return detail


def _validate_assessment_file(filename: str, content: bytes) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ASSESSMENT_FILE_EXTS:
        allowed = ", ".join(sorted(ASSESSMENT_FILE_EXTS))
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext or filename}'. Allowed: {allowed}.")
    if len(content) > ASSESSMENT_FILE_MAX_BYTES:
        raise HTTPException(status_code=400, detail="The file is larger than 10 MB.")
    if not content:
        raise HTTPException(status_code=400, detail="The file is empty.")
    if ext in ASSESSMENT_TEXT_EXTS:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="The file isn't readable text. Save it as UTF-8 and try again.")
        if GEMINI_KEY_PATTERN.search(text):
            raise HTTPException(status_code=400, detail=API_KEY_MESSAGE)
    elif ext == ".pdf":
        if not content.startswith(b"%PDF"):
            raise HTTPException(status_code=400, detail="The PDF file is damaged.")
    elif Image is not None:
        try:
            Image.open(io.BytesIO(content)).verify()
        except Exception:
            raise HTTPException(status_code=400, detail="The image file is damaged.")
    return ext


@router.get("/course/{course_id}/assessments/{key}")
async def get_assessment(
    course_id: str,
    key: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await ensure_course_access(db, user.id, course_id)
    assessment = await _load_assessment(db, course_id, key)
    s_res = await db.execute(select(UserAssessmentSubmission).filter_by(user_id=user.id, assessment_id=assessment.id))
    return _assessment_detail(assessment, s_res.scalars().first())


@router.post("/course/{course_id}/assessments/{key}/submission")
async def submit_assessment(
    course_id: str,
    key: str,
    submission_text: str = Form(...),
    link_url: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Saves (or replaces) a student's lab or capstone submission. Keeps a previously uploaded file
    when no new file is sent. Rejects anything containing a Gemini API key."""
    await ensure_course_access(db, user.id, course_id)
    assessment = await _load_assessment(db, course_id, key)
    s_res = await db.execute(select(UserAssessmentSubmission).filter_by(user_id=user.id, assessment_id=assessment.id))
    submission = s_res.scalars().first()
    if submission and submission.reviewed_at:
        raise HTTPException(status_code=409, detail="This submission has already been reviewed, so it can't be changed.")

    text = submission_text.replace("\x00", "").strip()
    if len(text) < ASSESSMENT_TEXT_MIN:
        raise HTTPException(status_code=400, detail="Write or paste your work before submitting.")
    if len(text) > ASSESSMENT_TEXT_MAX:
        raise HTTPException(status_code=400, detail="Your submission is longer than 20,000 characters. Attach long output as a file instead.")
    if GEMINI_KEY_PATTERN.search(text):
        raise HTTPException(status_code=400, detail=API_KEY_MESSAGE)

    link = (link_url or "").strip() or None
    if link and (not link.startswith("https://") or len(link) > 2048 or any(c.isspace() for c in link)):
        raise HTTPException(status_code=400, detail="The link must be a full https:// address.")
    if link and GEMINI_KEY_PATTERN.search(link):
        raise HTTPException(status_code=400, detail=API_KEY_MESSAGE)

    file_url = file_name = None
    if file is not None and file.filename:
        content = await file.read()
        ext = _validate_assessment_file(file.filename, content)
        uploads_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", "assessments")
        os.makedirs(uploads_dir, exist_ok=True)
        stored = f"{uuid.uuid4().hex}{ext}"
        with open(os.path.join(uploads_dir, stored), "wb") as f:
            f.write(content)
        file_url = f"/uploads/assessments/{stored}"
        file_name = os.path.basename(file.filename)[:255]

    if not submission:
        submission = UserAssessmentSubmission(id=uuid.uuid4(), user_id=user.id, assessment_id=assessment.id)
        db.add(submission)
    submission.submission_text = text
    submission.link_url = link
    if file_url:
        submission.file_url = file_url
        submission.file_name = file_name
    submission.status = "submitted"
    submission.submitted_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(submission)

    return _assessment_detail(assessment, submission)

