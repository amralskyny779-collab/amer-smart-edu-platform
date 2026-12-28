"""Main FastAPI entry point for منصة الأستاذ عامر السكيني التعليمية الذكية."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import FRONTEND_DIR, PLATFORM_NAME, PLATFORM_SLOGAN
from backend.database import init_db
from backend.routers import ai_search, auth_qr, curriculum, enterprise, exams_grades, lectures_media
from backend.seed_data import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_if_empty()
    yield


app = FastAPI(
    title=PLATFORM_NAME,
    description=f"{PLATFORM_SLOGAN} — منصة تعليمية عراقية ذكية متكاملة مع نظام RAG والبحث الذكي والمشاهدة دون إنترنت وتنزيل الدرجات.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(auth_qr.router)
app.include_router(curriculum.router)
app.include_router(lectures_media.router)
app.include_router(exams_grades.router)
app.include_router(ai_search.router)
app.include_router(enterprise.router)


@app.get("/api/health")
def health_check():
    return {
        "ok": True,
        "platform": PLATFORM_NAME,
        "slogan": PLATFORM_SLOGAN,
        "status": "operational",
    }


# Ensure static directories exist before mounting
for sub in ("assets", "vendor", "css", "js", "data", "media", "downloads"):
    (FRONTEND_DIR / sub).mkdir(parents=True, exist_ok=True)

# Serve PWA static assets
app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")
app.mount("/vendor", StaticFiles(directory=str(FRONTEND_DIR / "vendor")), name="vendor")
app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
app.mount("/data", StaticFiles(directory=str(FRONTEND_DIR / "data")), name="data")
app.mount("/media", StaticFiles(directory=str(FRONTEND_DIR / "media")), name="media")
app.mount("/downloads", StaticFiles(directory=str(FRONTEND_DIR / "downloads")), name="downloads")


@app.get("/manifest.json")
def manifest():
    return FileResponse(str(FRONTEND_DIR / "manifest.json"), media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    return FileResponse(str(FRONTEND_DIR / "sw.js"), media_type="application/javascript")


@app.get("/")
def root_index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))
