from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.modules.dat_san.player_router import router as dat_san_player_router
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
    app.include_router(dat_san_player_router)
    app.include_router(keo_router)
    app.include_router(uy_tin_router)
    app.include_router(khieu_nai_router)
    return app


app = create_app()
