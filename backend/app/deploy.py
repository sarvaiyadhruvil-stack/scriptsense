"""Single-service deployment entrypoint (Hugging Face Spaces, Docker).

Serves the built React frontend AND the v2 API (auth + AI-writing analysis) from one
FastAPI app on one port, so the whole platform is one URL. The trained model is not in
Git; at startup this downloads it from the Hugging Face model repo named in the MODEL_REPO
environment variable. If no model is available the AI-analysis endpoint returns 503 (never
a fake score), exactly as in local development.

Run with:  uvicorn app.deploy:app --host 0.0.0.0 --port 7860
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import analysis_v2, auth
from app.core.config import settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.core.exceptions import ScriptSenseError

FRONTEND_DIR = Path(os.environ.get("FRONTEND_DIR", "/app/frontend_dist"))


def _ensure_model() -> None:
    """Make the trained model available locally.

    If SCRIPTSENSE_MODEL_DIR already points at a usable model, do nothing. Otherwise, if
    MODEL_REPO is set, download that Hugging Face model repo (the contents of the run's
    ``best/`` folder) and point the analyzer at it.
    """
    current = settings.SCRIPTSENSE_MODEL_DIR
    if current and (Path(current) / "heads.pt").exists():
        return
    repo = os.environ.get("MODEL_REPO")
    if not repo:
        print("[deploy] No MODEL_REPO set and no local model; AI analysis will return 503.")
        return
    from huggingface_hub import snapshot_download

    target = os.environ.get("MODEL_CACHE_DIR", "/tmp/scriptsense_model")
    print(f"[deploy] Downloading model from '{repo}' -> {target} ...", flush=True)
    local = snapshot_download(repo_id=repo, local_dir=target,
                              token=os.environ.get("HF_TOKEN") or None)
    settings.SCRIPTSENSE_MODEL_DIR = local
    # Reset the cached analyzer so it picks up the new path on first request.
    try:
        analysis_v2.get_analyzer.cache_clear()
    except Exception:
        pass
    print(f"[deploy] Model ready at {local}", flush=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    try:
        _ensure_model()
    except Exception as exc:  # never crash startup on model issues
        print(f"[deploy] Model preparation failed: {type(exc).__name__}: {exc}", flush=True)
    yield
    await close_mongo_connection()


app = FastAPI(title="ScriptSense", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ScriptSenseError)
async def _sse_handler(request, exc: ScriptSenseError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message, "code": exc.code})


@app.exception_handler(StarletteHTTPException)
async def _http_handler(request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


# ---- API routes (registered BEFORE the SPA catch-all) ----
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(analysis_v2.router, prefix="/api/v2", tags=["Analysis v2"])


@app.get("/api/health")
def health():
    return {"status": "healthy", "model_configured": bool(settings.SCRIPTSENSE_MODEL_DIR)}


# ---- Serve the built frontend (single-page app) ----
if (FRONTEND_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")


@app.get("/{full_path:path}")
async def spa(full_path: str):
    """Serve a real static file if it exists, otherwise the SPA entry (index.html)."""
    candidate = FRONTEND_DIR / full_path
    if full_path and candidate.is_file():
        return FileResponse(candidate)
    index = FRONTEND_DIR / "index.html"
    if index.is_file():
        return FileResponse(index)
    return JSONResponse(status_code=404, content={"detail": "Not found"})
