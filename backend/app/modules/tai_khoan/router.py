"""Tầng Controller: chỉ nhận request và gọi Service."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.modules.tai_khoan import schemas as s
from app.modules.tai_khoan.models import NguoiDung, VaiTro
from app.modules.tai_khoan.service import TaiKhoanService

router = APIRouter(prefix="/api")


def get_service(db: Session = Depends(get_db)) -> TaiKhoanService:
    return TaiKhoanService(db)


nguoi_dung_thuong = require_roles(VaiTro.NGUOI_CHOI, VaiTro.CHU_SAN)  # actor của UC-03


@router.post("/auth/dang-ky", status_code=201, response_model=s.MessageResponse, tags=["UC-01"])
def dang_ky(data: s.DangKyRequest, service: TaiKhoanService = Depends(get_service)):
    service.dang_ky(data)
    return {"message": "Đăng ký tài khoản thành công"}


@router.post("/auth/dang-nhap", response_model=s.TokenResponse, tags=["UC-02"])
def dang_nhap(data: s.DangNhapRequest, service: TaiKhoanService = Depends(get_service)):
    return service.dang_nhap(data)


@router.get("/ho-so", response_model=s.HoSoResponse, tags=["UC-03"])
def xem_ho_so(
    user: NguoiDung = Depends(get_current_user),
    service: TaiKhoanService = Depends(get_service),
):
    return service.ho_so(user)


@router.patch("/ho-so", response_model=s.CapNhatHoSoResponse, tags=["UC-03"])
def cap_nhat_ho_so(
    data: s.CapNhatHoSoRequest,
    user: NguoiDung = Depends(nguoi_dung_thuong),
    service: TaiKhoanService = Depends(get_service),
):
    return {"message": "Cập nhật hồ sơ thành công", "ho_so": service.cap_nhat_ho_so(user, data)}


@router.post("/ho-so/doi-mat-khau", response_model=s.DoiMatKhauResponse, tags=["UC-03"])
def doi_mat_khau(
    data: s.DoiMatKhauRequest,
    user: NguoiDung = Depends(nguoi_dung_thuong),
    service: TaiKhoanService = Depends(get_service),
):
    token = service.doi_mat_khau(user, data)
    message = "Đổi mật khẩu thành công. Vui lòng đăng nhập lại với mật khẩu mới trên các thiết bị khác."
    return {"message": message, **token.model_dump()}


@router.get("/trinh-do", response_model=list[s.TrinhDoResponse], tags=["UC-03"])
def danh_sach_trinh_do(service: TaiKhoanService = Depends(get_service)):
    return service.repo.danh_sach_trinh_do()
