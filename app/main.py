from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.gzip import GZipMiddleware
from app.api.routes import router
from app.api.exception_handlers import register_exception_handlers
from app.api.middleware import APIKeyMiddleware, RequestContextMiddleware
from app.config import CORS_ORIGINS
from app.database.db import init_db
from app.scheduler.runtime import agent_scheduler_runtime
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):

    init_db()

    agent_scheduler_runtime.start()

    try:

        yield

    finally:

        await agent_scheduler_runtime.stop()


app = FastAPI(
    title="Engineering Productivity API",
    version="1.0.0",
    lifespan=lifespan
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(APIKeyMiddleware)
app.add_middleware(RequestContextMiddleware)


app.include_router(router)
register_exception_handlers(app)
