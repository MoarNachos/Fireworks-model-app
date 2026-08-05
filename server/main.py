"""FastAPI app for Fireworks Model Lab.

Dev:    .venv/bin/uvicorn server.main:app --reload --port 8000
Prod-ish single process: build the frontend (cd web && npm run build),
then uvicorn serves the API and the built React app together.

Requires FIREWORKS_API_KEY in .env — the key is read server-side only and
is never exposed to the browser.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

from . import database as db                    # noqa: E402
from .database_migration import migrate_db      # noqa: E402
from .runner import RunManager                  # noqa: E402
from .routes import (archetypes, judge, models, ratings, recipes,  # noqa: E402
                     recommendations, results, runs, test_cases)

log = logging.getLogger(__name__)

_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    migrate_db()
    orphaned = db.mark_orphaned_runs_failed()
    if orphaned:
        log.warning("marked %d orphaned run(s) as failed", orphaned)
    app.state.runner = RunManager()
    yield
    await app.state.runner.shutdown()


def create_app() -> FastAPI:
    app = FastAPI(title="Fireworks Model Lab", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for r in (models.router, runs.router, ratings.router, judge.router,
              results.router, test_cases.router, archetypes.router,
              recommendations.router, recipes.router):
        app.include_router(r)

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True}

    # Single-process mode: serve the built React app when web/dist exists.
    if _DIST.exists():
        app.mount("/assets", StaticFiles(directory=_DIST / "assets"),
                  name="assets")

        @app.get("/{full_path:path}")
        async def spa(full_path: str):
            target = _DIST / full_path
            if full_path and target.is_file():
                return FileResponse(target)
            return FileResponse(_DIST / "index.html")

    return app


app = create_app()
