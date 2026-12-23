from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (registers every table on Base.metadata)
from .db import SessionLocal, ensure_schema
from .routers import ai, consumer, health, insights, scientist, summary
from .seed import ensure_studies, seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_schema()  # creates missing tables and adds missing columns to older databases
    # Render's free tier wipes the disk on restart, so rebuild the mock data whenever the DB is empty.
    seed_database()
    with SessionLocal() as db:
        ensure_studies(db)  # databases made before studies existed get them added
    yield


app = FastAPI(title="Glow Lab API", version="0.4.0", lifespan=lifespan)

# Local prototype only: the Vite dev server runs on a different port.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(summary.router, prefix="/api")
app.include_router(consumer.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(scientist.router, prefix="/api")

# --- Production: serve the built React app from the same server -------------------------
# Present only after `npm run build` (or inside the Docker image). In local dev the Vite
# server serves the front end instead, so this block does nothing.
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if (FRONTEND_DIST / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        candidate = (FRONTEND_DIST / full_path).resolve()
        if candidate.is_file() and FRONTEND_DIST in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")  # client-side routes
