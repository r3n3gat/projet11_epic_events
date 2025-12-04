from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from epic_events.api.deps import init_app_deps
from epic_events.api.routers.auth import router as auth_router
from epic_events.api.routers.clients import router as clients_router
from epic_events.api.routers.contracts import router as contracts_router
from epic_events.api.routers.events import router as events_router
from epic_events.api.routers.users import router as users_router

logger = logging.getLogger(__name__)

app = FastAPI(title="EpicEvents API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # à resserrer en prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging + Sentry + settings
init_app_deps(app)


@app.on_event("startup")
async def on_startup() -> None:
    logger.info("EpicEvents API démarrée")


@app.get("/healthz", tags=["system"])
def healthz():
    return {"status": "ok"}


app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(clients_router, prefix="/clients", tags=["clients"])
app.include_router(contracts_router, prefix="/contracts", tags=["contracts"])
app.include_router(events_router, prefix="/events", tags=["events"])
