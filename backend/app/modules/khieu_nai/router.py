"""Controller cho khiếu nại người chơi (UC-16) và xử lý khiếu nại Admin (UC-28)."""
from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.domain_enums import TrangThaiKhieuNai
from app.modules.khieu_nai.schemas import (
    KhieuNaiResponse, TaoKhieuNaiRequest, UploadAnhResponse, XuLyKhieuNaiRequest,
)
from app.modules.khieu_nai.service import KhieuNaiService
from app.modules.tai_khoan.models import NguoiDung, VaiTro

router = APIRouter(prefix="/api")

nguoi_choi_only = require_roles(VaiTro.NGUOI_CHOI)
admin_only = require_roles(VaiTro.ADMIN)


def get_service(db: Session = Depends(get_db)) -> KhieuNaiService:
    return KhieuNaiService(db)


@router.post(
    "/khieu-nai/upload-anh",
    status_code=201,
    response_model=UploadAnhResponse,
    tags=["UC-16"],
)
def tai_anh_bang_chung(
    file: UploadFile = File(...),
    _: NguoiDung = Depends(nguoi_choi_only),
    service: KhieuNaiService = Depends(get_service),
):
    return UploadAnhResponse(duong_dan=service.tai_anh_bang_chung(file))


@router.post("/khieu-nai", status_code=201, response_model=KhieuNaiResponse, tags=["UC-16"])
def gui_khieu_nai(
    data: TaoKhieuNaiRequest,
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KhieuNaiService = Depends(get_service),
):
    return service.gui_khieu_nai(user, data)


@router.get("/khieu-nai/cua-toi", response_model=list[KhieuNaiResponse], tags=["UC-16"])
def danh_sach_khieu_nai_cua_toi(
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KhieuNaiService = Depends(get_service),
):
    return service.danh_sach_cua_toi(user)


@router.get("/admin/khieu-nai", response_model=list[KhieuNaiResponse], tags=["UC-28"])
def danh_sach_kanban(
    trang_thai: TrangThaiKhieuNai | None = Query(default=None),
    _: NguoiDung = Depends(admin_only),
    service: KhieuNaiService = Depends(get_service),
):
    return service.danh_sach_kanban(trang_thai)


@router.post(
    "/admin/khieu-nai/{id_khieu_nai}/tiep-nhan",
    response_model=KhieuNaiResponse,
    tags=["UC-28"],
)
def tiep_nhan_khieu_nai(
    id_khieu_nai: int,
    admin: NguoiDung = Depends(admin_only),
    service: KhieuNaiService = Depends(get_service),
):
    return service.tiep_nhan(admin, id_khieu_nai)


@router.post(
    "/admin/khieu-nai/{id_khieu_nai}/xu-ly",
    response_model=KhieuNaiResponse,
    tags=["UC-28"],
)
def xu_ly_khieu_nai(
    id_khieu_nai: int,
    data: XuLyKhieuNaiRequest,
    admin: NguoiDung = Depends(admin_only),
    service: KhieuNaiService = Depends(get_service),
):
    return service.xu_ly(admin, id_khieu_nai, data)
