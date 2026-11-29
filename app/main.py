
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router

BASE_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="AI Game Master",
    description="A text adventure powered by a local AI model.",
    version="1.0.0",
)

app.include_router(router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {
        "ok": True,
        "status": "healthy",
        "service": "AI Game Master",
    }


app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend",
)
