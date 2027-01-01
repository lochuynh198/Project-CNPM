from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.modules.co_so.router import router as co_so_router
from app.modules.dat_san.booking_router import router as booking_router
from app.modules.dat_san.schedule_router import router as schedule_router
from app.modules.keo.router import router as keo_router
from app.modules.khieu_nai.router import router as khieu_nai_router
from app.modules.tai_khoan.router import router as tai_khoan_router
from app.modules.uy_tin.router import router as uy_tin_router


def create_app() -> FastAPI:
    settings = get_settings()  # thiếu JWT_SECRET thì dừng ngay khi khởi động
    app = FastAPI(title="Badminton Connect API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_error_handlers(app)
    app.include_router(tai_khoan_router)
    app.include_router(co_so_router)
    app.include_router(schedule_router)
    app.include_router(booking_router)
    app.include_router(keo_router)
    app.include_router(uy_tin_router)
    app.include_router(khieu_nai_router)
    upload_dir = Path(__file__).resolve().parents[1] / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")
    return app


app = create_app()
