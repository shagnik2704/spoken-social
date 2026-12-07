"""Short-lived signed JWT handoff for Spoken Social -> Spoken Tutorial Forums SSO."""

import os
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlparse

from jose import jwt

from models.user import User

FORUM_SSO_ALGORITHM = "HS256"
FORUM_SSO_TOKEN_TTL_SECONDS = 60
FORUM_SSO_ISSUER = "spoken-social"
FORUM_SSO_AUDIENCE = "spoken-forums"
DEFAULT_FORUMS_BASE_URL = "https://forums.spoken-tutorial.org"


def get_forums_base_url() -> str:
    return (os.getenv("FORUMS_BASE_URL") or DEFAULT_FORUMS_BASE_URL).strip().rstrip("/")


def get_forum_sso_secret() -> str:
    return (os.getenv("FORUM_SSO_SECRET") or "").strip()


def _clean_relative_path(raw_path: str | None) -> str | None:
    """Return raw_path if it is a safe relative path starting with '/', else None."""
    if not raw_path:
        return None
    candidate = raw_path.strip()
    if not candidate or "\\" in candidate or "\r" in candidate or "\n" in candidate:
        return None
    if candidate.startswith("/") and not candidate.startswith("//"):
        return candidate
    return None


def sanitize_forum_next(raw_next: str | None, forums_base_url: str | None = None) -> str:
    """Restrict the post-login destination to a safe relative path on Forums."""
    if not raw_next:
        return "/"

    candidate = raw_next.strip()
    if not candidate or "\\" in candidate or "\r" in candidate or "\n" in candidate:
        return "/"

    parsed = urlparse(candidate)
    if parsed.scheme or parsed.netloc:
        if parsed.scheme not in ("http", "https"):
            return "/"
        base = forums_base_url or get_forums_base_url()
        allowed_hosts = {h for h in (urlparse(base).hostname, "forums.spoken-tutorial.org") if h}
        if parsed.hostname not in allowed_hosts:
            return "/"
        path = parsed.path or "/"
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{path}?{parsed.query}" if parsed.query else path

    return _clean_relative_path(candidate) or "/"


def sanitize_social_return_to(raw_return_to: str | None) -> str:
    """Restrict Back-to-Social return_to to a safe relative path on Spoken Social."""
    return _clean_relative_path(raw_return_to) or "/"


def create_forum_sso_token(user: User, secret: str, return_to: str | None = None) -> str:
    """Mint a short-lived HS256 JWT asserting the authenticated Social user."""
    now = datetime.now(timezone.utc)
    payload = {
        "iss": FORUM_SSO_ISSUER,
        "aud": FORUM_SSO_AUDIENCE,
        "sub": str(user.id),
        "email": user.email,
        "name": user.display_name or "",
        "username": user.username,
        "swayam_sub": user.swayam_sub,
        "return_to": sanitize_social_return_to(return_to),
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=FORUM_SSO_TOKEN_TTL_SECONDS)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=FORUM_SSO_ALGORITHM)


def build_forum_sso_redirect_url(
    user: User,
    next_path: str | None = None,
    return_to: str | None = None,
) -> str:
    """Build the Forums SSO handoff URL for the given authenticated user."""
    secret = get_forum_sso_secret()
    if not secret:
        raise ValueError("FORUM_SSO_SECRET is not configured")

    base_url = get_forums_base_url()
    clean_next = sanitize_forum_next(next_path, forums_base_url=base_url)
    token = create_forum_sso_token(user, secret, return_to=return_to)
    query = urlencode({"token": token, "next": clean_next})
    return f"{base_url}/sso/social-login/?{query}"
