import os
import sys
import uuid
from urllib.parse import parse_qs, urlparse

import pytest
from jose import jwt

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.user import User
from services.forum_sso import (
    FORUM_SSO_ALGORITHM,
    FORUM_SSO_AUDIENCE,
    FORUM_SSO_ISSUER,
    FORUM_SSO_TOKEN_TTL_SECONDS,
    sanitize_forum_next,
    sanitize_social_return_to,
)
from services.jwt import create_access_token

pytestmark = pytest.mark.asyncio(loop_scope="session")


def test_sanitize_forum_next():
    assert sanitize_forum_next(None) == "/"
    assert sanitize_forum_next("") == "/"
    assert sanitize_forum_next("/new-question/?category=Linux&minute_range=0-1") == (
        "/new-question/?category=Linux&minute_range=0-1"
    )
    assert (
        sanitize_forum_next("https://forums.spoken-tutorial.org/filter/Linux/?page=2")
        == "/filter/Linux/?page=2"
    )
    assert sanitize_forum_next("https://forums.spoken-tutorial.org") == "/"

    # Reject open redirects and malformed targets
    assert sanitize_forum_next("https://evil.example.com/phish") == "/"
    assert sanitize_forum_next("//evil.example.com/phish") == "/"
    assert sanitize_forum_next("javascript:alert(1)") == "/"
    assert sanitize_forum_next("/ok\r\nSet-Cookie: a=b") == "/"
    assert sanitize_forum_next("/ok\\evil") == "/"

    assert sanitize_social_return_to(None) == "/"
    assert sanitize_social_return_to("/courses/linux?tab=overview") == "/courses/linux?tab=overview"
    assert sanitize_social_return_to("https://evil.example.com/") == "/"
    assert sanitize_social_return_to("//evil.example.com/") == "/"


async def test_forum_sso_requires_auth(client):
    res = await client.post("/api/auth/forum-sso", json={"next": "/"})
    assert res.status_code in (401, 403)


async def test_forum_sso_missing_secret_returns_503(client, db, monkeypatch):
    monkeypatch.delenv("FORUM_SSO_SECRET", raising=False)

    user = User(
        id=uuid.uuid4(),
        username="@forum_test_nosecret",
        display_name="Test Learner",
        email="nosecret@example.com",
        role="student",
    )
    db.add(user)
    await db.commit()

    token = create_access_token(user_id=str(user.id), effective_role="student")
    res = await client.post(
        "/api/auth/forum-sso",
        json={"next": "/"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 503


async def test_forum_sso_mints_valid_handoff_url(client, db, monkeypatch):
    secret = "test-forum-sso-shared-secret-32chars"
    monkeypatch.setenv("FORUM_SSO_SECRET", secret)
    monkeypatch.setenv("FORUMS_BASE_URL", "https://forums.spoken-tutorial.org")

    user = User(
        id=uuid.uuid4(),
        username="@swayam_learner1",
        display_name="Asha Learner",
        email="asha.learner@example.com",
        role="student",
        swayam_sub="swayam-sub-12345",
    )
    db.add(user)
    await db.commit()

    access_token = create_access_token(user_id=str(user.id), effective_role="student")
    res = await client.post(
        "/api/auth/forum-sso",
        json={
            "next": "https://forums.spoken-tutorial.org/new-question/?category=Linux",
            "return_to": "/courses/linux/tutorials/3/video",
        },
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert res.status_code == 200
    redirect_url = res.json()["redirectUrl"]

    parsed = urlparse(redirect_url)
    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == (
        "https://forums.spoken-tutorial.org/sso/social-login/"
    )
    qs = parse_qs(parsed.query)
    assert qs["next"] == ["/new-question/?category=Linux"]

    handoff_token = qs["token"][0]
    claims = jwt.decode(
        handoff_token,
        secret,
        algorithms=[FORUM_SSO_ALGORITHM],
        audience=FORUM_SSO_AUDIENCE,
        issuer=FORUM_SSO_ISSUER,
    )
    assert claims["sub"] == str(user.id)
    assert claims["email"] == "asha.learner@example.com"
    assert claims["name"] == "Asha Learner"
    assert claims["username"] == "@swayam_learner1"
    assert claims["swayam_sub"] == "swayam-sub-12345"
    assert claims["return_to"] == "/courses/linux/tutorials/3/video"
    assert claims["jti"]
    assert claims["exp"] - claims["iat"] == FORUM_SSO_TOKEN_TTL_SECONDS


async def test_forum_sso_sanitizes_unsafe_next_and_blocks_impersonation(client, db, monkeypatch):
    secret = "test-forum-sso-shared-secret-32chars"
    monkeypatch.setenv("FORUM_SSO_SECRET", secret)

    student = User(
        id=uuid.uuid4(),
        username="@forum_student_2",
        display_name="Student Two",
        email="student2@example.com",
        role="student",
    )
    admin = User(
        id=uuid.uuid4(),
        username="@forum_admin_1",
        display_name="Admin User",
        email="admin.forum@example.com",
        role="admin",
    )
    db.add_all([student, admin])
    await db.commit()

    student_token = create_access_token(user_id=str(student.id), effective_role="student")
    res = await client.post(
        "/api/auth/forum-sso",
        json={
            "next": "https://evil.example.com/steal",
            "return_to": "https://evil.example.com/bounce",
        },
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res.status_code == 200
    qs = parse_qs(urlparse(res.json()["redirectUrl"]).query)
    assert qs["next"] == ["/"]
    claims = jwt.decode(
        qs["token"][0],
        secret,
        algorithms=[FORUM_SSO_ALGORITHM],
        audience=FORUM_SSO_AUDIENCE,
        issuer=FORUM_SSO_ISSUER,
    )
    assert claims["return_to"] == "/"

    imp_token = create_access_token(
        user_id=str(admin.id),
        effective_user_id=str(student.id),
        effective_role="student",
        is_impersonating=True,
    )
    imp_res = await client.post(
        "/api/auth/forum-sso",
        json={"next": "/"},
        headers={"Authorization": f"Bearer {imp_token}"},
    )
    assert imp_res.status_code == 403
