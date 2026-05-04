from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes.pages import router as pages_router
from app.api.router import api_router
from app.core.config import get_settings
from app.db.session import SessionLocal, init_db
from app.services.auth_service import AuthService

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        AuthService(db).ensure_default_doctor()
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/presentation/static"), name="static")
app.include_router(api_router, prefix=settings.api_prefix)
app.include_router(pages_router, tags=["pages"])


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
