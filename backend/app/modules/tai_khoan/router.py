"""Tầng Controller: chỉ nhận request và gọi Service."""
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.modules.tai_khoan import schemas as s
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, VaiTro
from app.modules.tai_khoan.service import TaiKhoanService

router = APIRouter(prefix="/api")


def get_service(db: Session = Depends(get_db)) -> TaiKhoanService:
    return TaiKhoanService(db)


nguoi_dung_thuong = require_roles(VaiTro.NGUOI_CHOI, VaiTro.CHU_SAN)  # actor của UC-03
admin_only = require_roles(VaiTro.ADMIN)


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


@router.get("/admin/nguoi-dung", response_model=s.AdminNguoiDungListResponse, tags=["UC-26"])
def admin_danh_sach_nguoi_dung(
    tu_khoa: str | None = Query(default=None, max_length=150),
    vai_tro: VaiTro | None = Query(default=None),
    trang_thai: TrangThaiTaiKhoan | None = Query(default=None),
    uy_tin_duoi_60: bool = Query(default=False),
    page: int = Query(default=1, ge=1, le=10_000),
    page_size: int = Query(default=20, ge=1, le=50),
    _: NguoiDung = Depends(admin_only),
    service: TaiKhoanService = Depends(get_service),
):
    return service.admin_danh_sach_nguoi_dung(
        tu_khoa=tu_khoa,
        vai_tro=vai_tro,
        trang_thai=trang_thai,
        uy_tin_duoi_60=uy_tin_duoi_60,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/admin/nguoi-dung/{user_id}",
    response_model=s.AdminNguoiDungDetailResponse,
    tags=["UC-26"],
)
def admin_chi_tiet_nguoi_dung(
    user_id: int = Path(ge=1, le=9_223_372_036_854_775_807),
    _: NguoiDung = Depends(admin_only),
    service: TaiKhoanService = Depends(get_service),
):
    return service.admin_chi_tiet_nguoi_dung(user_id)


@router.patch(
    "/admin/nguoi-dung/{user_id}/trang-thai",
    response_model=s.AdminNguoiDungItemResponse,
    tags=["UC-26"],
)
def admin_che_tai_tai_khoan(
    data: s.AdminCheTaiTaiKhoanRequest,
    user_id: int = Path(ge=1, le=9_223_372_036_854_775_807),
    admin: NguoiDung = Depends(admin_only),
    service: TaiKhoanService = Depends(get_service),
):
    return service.admin_che_tai_tai_khoan(admin.id, user_id, data)
