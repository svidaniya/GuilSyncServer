"""Aplicação FastAPI da API de sincronização."""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app import database
from app.limiter import limiter
from app.routes import data, system, tokens


@asynccontextmanager
async def lifespan(_app: FastAPI):
    database.init_db()
    yield


def rate_limit_handler(request: Request, _exc: RateLimitExceeded) -> JSONResponse:
    retry_after = 1
    try:
        limit_item, keys = request.state.view_rate_limit
        reset_at, _remaining = request.app.state.limiter.limiter.get_window_stats(
            limit_item, *keys
        )
        retry_after = max(1, int(reset_at - time.time()) + 1)
    except Exception:
        # The limit headers are best effort; the 429 itself must always be returned.
        pass
    return JSONResponse(
        {"detail": "Limite de requisições excedido. Tente novamente mais tarde."},
        status_code=429,
        headers={"Retry-After": str(retry_after)},
    )


app = FastAPI(
    title="GuiL Sync API",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
app.include_router(tokens.router)
app.include_router(data.router)
app.include_router(system.router)
