"""Rotas públicas de estado, informações e ajuda."""

from fastapi import APIRouter, Request

from app.config import settings
from app.limiter import limiter

router = APIRouter(tags=["system"])

SERVER_NAME = "Oficial GuiL Sync API"
AUTO_REFRESH_SECONDS = 5

HELP_TEXT = """
Oficial GuiL Sync API: Sinta-se à vontade para usar esta API gratuita para sincronizar seus dados no GuiL entre dispositivos.

Aviso: Este servidor roda em plataformas de hospedagem gratuitas, o que significa que pode haver instabilidades, lentidão ou falhas ocasionais na sincronização entre os aplicativos.

Quer mais estabilidade ou controle total dos seus dados? Você pode hospedar seu próprio servidor de sincronização usando o código oficial e até disponibilizá-lo como alternativa para a comunidade:
https://github.com/svidaniya/GuilSyncServer
"""


@router.get("/health")
@limiter.limit(settings.rate_limit_system)
async def health(request: Request) -> dict[str, str]:
    return {"status": "ok"}


@router.get("/help")
@limiter.limit(settings.rate_limit_system)
async def help_text(request: Request) -> dict[str, str]:
    return {"detail": HELP_TEXT}


@router.get("/about")
@limiter.limit(settings.rate_limit_system)
async def about(request: Request) -> dict[str, str | int]:
    return {"name": SERVER_NAME, "auto_refresh": AUTO_REFRESH_SECONDS}
