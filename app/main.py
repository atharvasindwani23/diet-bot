from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routers.webhook import router as webhook_router
from app.services.scheduler import setup_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_scheduler()
    yield


app = FastAPI(title="Diet Accountability Bot", lifespan=lifespan)
app.include_router(webhook_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
