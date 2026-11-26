"""Limite de requisições por requisitante (IP)."""

from slowapi import Limiter
from starlette.requests import Request

from app.config import settings


def client_key(request: Request) -> str:
    if settings.trust_forwarded_for:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            candidate = forwarded.split(",")[0].strip()
            if candidate:
                return candidate
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=client_key)
