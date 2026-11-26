"""Rotas do pacote criptografado do perfil."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app import database, security
from app.config import settings
from app.limiter import limiter

router = APIRouter(tags=["data"])


class DataPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data: str = Field(min_length=1)


async def read_limited_body(request: Request) -> bytes:
    content_length = request.headers.get("content-length")
    if content_length is not None and content_length.isdigit():
        if int(content_length) > settings.max_body_bytes:
            raise HTTPException(status_code=413, detail="Pacote maior que o limite.")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > settings.max_body_bytes:
            raise HTTPException(status_code=413, detail="Pacote maior que o limite.")
    return bytes(body)


def parse_payload(body: bytes) -> DataPayload:
    try:
        return DataPayload.model_validate_json(body)
    except (ValidationError, UnicodeDecodeError) as error:
        raise HTTPException(status_code=422, detail="Corpo inválido.") from error


@router.post("/data")
@limiter.limit(settings.rate_limit_data)
async def save_data(request: Request) -> dict[str, str]:
    token_hash = security.require_token(request)
    payload = parse_payload(await read_limited_body(request))
    if len(payload.data.encode("utf-8")) > settings.max_data_bytes:
        raise HTTPException(status_code=413, detail="Pacote maior que o limite.")
    updated_at = database.save_data(token_hash, payload.data)
    if updated_at is None:
        raise security.unauthorized()
    return {"updated_at": updated_at}


@router.get("/data")
@limiter.limit(settings.rate_limit_data)
async def get_data(request: Request) -> dict[str, str | None]:
    token_hash = security.require_token(request)
    stored = database.load_data(token_hash)
    if stored is None:
        raise security.unauthorized()
    data, updated_at = stored
    return {"data": data, "updated_at": updated_at}


@router.get("/last_commit")
@limiter.limit(settings.rate_limit_last_commit)
async def last_commit(request: Request) -> dict[str, str | None]:
    token_hash = security.require_token(request)
    stored = database.load_data(token_hash)
    if stored is None:
        raise security.unauthorized()
    return {"last_commit": stored[1]}
