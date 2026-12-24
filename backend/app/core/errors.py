"""Định dạng lỗi chung cho toàn bộ API: {"code", "message", "errors"}."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

SYSTEM_ERROR = "Hệ thống đang gặp sự cố tạm thời. Vui lòng thử lại sau ít phút."


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, errors: dict[str, str] | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.errors = status, code, message, errors or {}


def _body(status: int, code: str, message: str, errors: dict[str, str]) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(
        {"code": code, "message": message, "errors": errors}, status_code=status, headers=headers
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def app_error(_: Request, exc: AppError):
        return _body(exc.status, exc.code, exc.message, exc.errors)

    @app.exception_handler(RequestValidationError)
    def validation_error(_: Request, exc: RequestValidationError):
        # Không trả lại giá trị người dùng nhập (tránh lộ mật khẩu)
        errors: dict[str, str] = {}
        for e in exc.errors():
            field = str(e["loc"][-1])
            if e["type"] == "missing":
                msg = "Trường này là bắt buộc"
            elif e["type"] == "extra_forbidden":
                msg = "Không được phép gửi trường này"
            elif e["type"] == "value_error" and "error" in e.get("ctx", {}):
                msg = str(e["ctx"]["error"])
            elif field == "email":
                msg = "Email không hợp lệ"
            else:
                msg = "Giá trị không hợp lệ"
            errors.setdefault(field, msg)
        return _body(422, "DU_LIEU_KHONG_HOP_LE", next(iter(errors.values())), errors)

    @app.exception_handler(SQLAlchemyError)
    def database_error(_: Request, exc: SQLAlchemyError):
        logger.error("Lỗi cơ sở dữ liệu: %s", type(exc).__name__)
        return _body(503, "LOI_HE_THONG", SYSTEM_ERROR, {})
