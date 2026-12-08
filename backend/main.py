import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router
from database import check_db_health, init_db

MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await run_in_threadpool(init_db)
    yield

app = FastAPI(title="Visage AI Ensemble Backend", version="2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v2")

@app.get("/")
def read_root():
    return {"status": "Visage AI Core is running", "version": "2.0"}

@app.get("/health")
async def health_check(response: Response):
    model_ready = os.path.isfile(MODEL_PATH)
    db_ready = False
    try:
        db_ready = await run_in_threadpool(check_db_health)
    except Exception:
        db_ready = False

    if not (model_ready and db_ready):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "database": db_ready, "model": model_ready}

    return {"status": "ok", "database": True, "model": True}
