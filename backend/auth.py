"""Senha compartilhada para o mentor pessoal. Sem MENTOR_ACCESS_KEY, fica aberto (dev local)."""

from __future__ import annotations

import hmac
import os
import secrets

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

OPEN_PREFIXES = (
    "/api/health",
    "/api/login",
    "/api/session",
    "/css/",
    "/js/",
    "/assets/",
)
OPEN_EXACT = {"/", "/favicon.ico", "/login"}


def access_key() -> str:
    return (os.environ.get("MENTOR_ACCESS_KEY") or "").strip()


def secret_key() -> str:
    return (os.environ.get("SECRET_KEY") or "mentor-cloud-dev-change-me").strip()


def auth_required() -> bool:
    return bool(access_key())


def in_cloud() -> bool:
    return bool(os.environ.get("RENDER") or os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RAILWAY_PROJECT_ID"))


def check_password(candidate: str) -> bool:
    expected = access_key()
    if not expected:
        return True
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def is_open_path(path: str) -> bool:
    if path in OPEN_EXACT:
        return True
    return any(path == p or path.startswith(p) for p in OPEN_PREFIXES)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not auth_required():
            return await call_next(request)
        path = request.url.path
        if is_open_path(path):
            return await call_next(request)
        if request.session.get("auth") is True:
            return await call_next(request)
        if path.startswith("/api/"):
            return JSONResponse({"detail": "auth_required"}, status_code=401)
        return await call_next(request)


def new_csrf() -> str:
    return secrets.token_urlsafe(16)
