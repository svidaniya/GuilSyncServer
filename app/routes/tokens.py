"""Rotas de criação e remoção de token."""

from fastapi import APIRouter, Request, Response

from app import database, security
from app.config import settings
from app.limiter import limiter

router = APIRouter(tags=["tokens"])


@router.post("/tokens", status_code=201)
@limiter.limit(settings.rate_limit_tokens)
async def create_token(request: Request) -> dict[str, str]:
    return {"token": security.create_token()}


@router.delete("/tokens", status_code=204)
@limiter.limit(settings.rate_limit_tokens)
async def delete_token(request: Request) -> Response:
    token_hash = security.require_token(request)
    database.delete_token(token_hash)
    return Response(status_code=204)
