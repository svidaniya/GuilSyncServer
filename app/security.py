"""Token opaco: a API guarda apenas o SHA-256 do token."""

import hashlib
import secrets

from fastapi import HTTPException, Request

from app import database

TOKEN_BYTES = 64
TOKEN_ATTEMPTS = 5


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def read_bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization")
    if not header:
        return None
    parts = header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Token ausente ou inválido.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_token(request: Request) -> str:
    token = read_bearer_token(request)
    if token is None:
        raise unauthorized()
    token_hash = hash_token(token)
    if not database.token_exists(token_hash):
        raise unauthorized()
    return token_hash


def create_token() -> str:
    for _ in range(TOKEN_ATTEMPTS):
        token = secrets.token_urlsafe(TOKEN_BYTES)
        if database.insert_token(hash_token(token)):
            return token
    raise HTTPException(status_code=500, detail="Não foi possível gerar o token.")
