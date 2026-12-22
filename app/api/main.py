"""FastAPI entry point. Run with: uv run uvicorn app.api.main:app --port 3000"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load settings once at startup so a missing variable fails fast
    # instead of on the first request that needs it.
    get_settings()
    yield


app = FastAPI(title="Vulpes", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
