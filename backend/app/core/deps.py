"""Xác thực và phân quyền dùng chung cho cả nhóm.

    user: NguoiDung = Depends(get_current_user)              # chỉ cần đăng nhập
    user: NguoiDung = Depends(require_roles(VaiTro.CHU_SAN)) # giới hạn vai trò
    ensure_owner(co_so.id_chu_san, user)                     # chỉ chủ sở hữu (BR-67)
"""
import hmac

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import decode_access_token, now_utc, password_stamp
from app.modules.tai_khoan.models import NguoiDung, VaiTro

bearer = HTTPBearer(auto_error=False)

SESSION_EXPIRED = "Phiên đăng nhập không hợp lệ hoặc đã hết hạn. Vui lòng đăng nhập lại."
ACCOUNT_LOCKED = (
    "Tài khoản của bạn đã bị khóa. Vui lòng liên hệ Quản trị viên để được hỗ trợ khiếu nại."
)


def _unauthorized() -> AppError:
    return AppError(401, "PHIEN_KHONG_HOP_LE", SESSION_EXPIRED)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> NguoiDung:
    if credentials is None:
        raise _unauthorized()
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise _unauthorized()

    # Đọc lại từ CSDL để việc khóa tài khoản / đổi mật khẩu có hiệu lực ngay
    user = db.get(NguoiDung, user_id)
    if user is None or not hmac.compare_digest(
        str(payload["pv"]), password_stamp(user.mat_khau_hash)
    ):
        raise _unauthorized()
    if user.bi_khoa(now_utc()):  # BR-05
        raise AppError(403, "TAI_KHOAN_BI_KHOA", ACCOUNT_LOCKED)
    return user


def require_roles(*roles: VaiTro):
    def dependency(user: NguoiDung = Depends(get_current_user)) -> NguoiDung:
        if user.vai_tro not in roles:
            raise AppError(403, "KHONG_CO_QUYEN", "Bạn không có quyền thực hiện thao tác này.")
        return user

    return dependency


def ensure_owner(owner_id: int, user: NguoiDung) -> None:
    if owner_id != user.id:
        raise AppError(403, "KHONG_CO_QUYEN", "Bạn không có quyền thực hiện thao tác này.")
