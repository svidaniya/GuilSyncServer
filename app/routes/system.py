"""Rotas públicas de estado e ajuda."""

from fastapi import APIRouter, Request

from app.config import settings
from app.limiter import limiter

router = APIRouter(tags=["system"])

HELP_TEXT = """GuiL Sync API: guarda o último pacote criptografado de cada token.
Envie o token somente no header Authorization: Bearer <token>.
POST /tokens cria um token e o devolve uma única vez.
POST /data salva/substitui o último pacote; GET /data devolve o pacote atual.
GET /last_commit devolve o timestamp do último envio.
DELETE /tokens apaga o token e o pacote ligado a ele.
O conteúdo de data é opaco: a API não descriptografa nem interpreta.
Os limites são aplicados por IP e podem devolver 429 com Retry-After."""


@router.get("/health")
@limiter.limit(settings.rate_limit_system)
async def health(request: Request) -> dict[str, str]:
    return {"status": "ok"}


@router.get("/help")
@limiter.limit(settings.rate_limit_system)
async def help_text(request: Request) -> dict[str, str]:
    return {"detail": HELP_TEXT}
