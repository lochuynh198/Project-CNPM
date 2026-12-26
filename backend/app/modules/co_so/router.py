from datetime import time

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.domain_enums import TrangThaiCoSo
from app.modules.co_so import schemas as s
from app.modules.co_so.service import CoSoService
from app.modules.tai_khoan.models import NguoiDung, VaiTro

router = APIRouter(prefix="/api")
chu_san_only = require_roles(VaiTro.CHU_SAN)
admin_only = require_roles(VaiTro.ADMIN)


def get_service(db: Session = Depends(get_db)) -> CoSoService:
    return CoSoService(db)


@router.get("/co-so", response_model=s.CoSoListResponse, tags=["UC-04"])
def tim_kiem_co_so(
    tu_khoa: str | None = Query(default=None, max_length=150),
    quan_huyen: str | None = Query(default=None, max_length=100),
    gia_tu: int | None = Query(default=None, ge=0),
    gia_den: int | None = Query(default=None, ge=0),
    khung_gio: time | None = Query(default=None),
    tien_ich_ids: list[int] | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    service: CoSoService = Depends(get_service),
):
    return service.tim_kiem_co_so(
        tu_khoa=tu_khoa,
        quan_huyen=quan_huyen,
        gia_tu=gia_tu,
        gia_den=gia_den,
        khung_gio=khung_gio,
        tien_ich_ids=tien_ich_ids,
        page=page,
        page_size=page_size,
    )


@router.get("/co-so/{co_so_id}", response_model=s.CoSoDetailResponse, tags=["UC-05"])
def chi_tiet_co_so(
    co_so_id: int,
    service: CoSoService = Depends(get_service),
):
    return service.chi_tiet_co_so(co_so_id)


@router.get("/tien-ich", response_model=list[s.TienIchResponse], tags=["UC-04"])
def danh_sach_tien_ich(service: CoSoService = Depends(get_service)):
    return service.repo.danh_sach_tien_ich()


@router.get("/chu-san/co-so", response_model=list[s.ChuSanCoSoResponse], tags=["UC-17"])
def danh_sach_co_so_cua_toi(
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.danh_sach_co_so_cua_toi(user.id)


@router.post(
    "/chu-san/co-so",
    status_code=201,
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-23"],
)
def dang_ky_co_so(
    data: s.DangKyCoSoRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.dang_ky_co_so(user.id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def cap_nhat_co_so(
    co_so_id: int,
    data: s.CapNhatCoSoRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.cap_nhat_co_so(user.id, co_so_id, data)


@router.post(
    "/chu-san/co-so/{co_so_id}/san-con",
    status_code=201,
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def them_san_con(
    co_so_id: int,
    data: s.SanConRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.them_san_con(user.id, co_so_id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}/san-con/{san_con_id}",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def cap_nhat_san_con(
    co_so_id: int,
    san_con_id: int,
    data: s.SanConRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.cap_nhat_san_con(user.id, co_so_id, san_con_id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}/san-con/{san_con_id}/trang-thai",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-17"],
)
def doi_trang_thai_san_con(
    co_so_id: int,
    san_con_id: int,
    data: s.CapNhatTrangThaiSanConRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.doi_trang_thai_san_con(user.id, co_so_id, san_con_id, data.trang_thai)


@router.get(
    "/chu-san/co-so/{co_so_id}/bang-gia",
    response_model=list[s.BangGiaResponse],
    tags=["UC-18"],
)
def danh_sach_bang_gia(
    co_so_id: int,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.danh_sach_bang_gia(user.id, co_so_id)


@router.post(
    "/chu-san/co-so/{co_so_id}/bang-gia",
    status_code=201,
    response_model=s.BangGiaResponse,
    tags=["UC-18"],
)
def them_bang_gia(
    co_so_id: int,
    data: s.BangGiaRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.them_bang_gia(user.id, co_so_id, data)


@router.patch(
    "/chu-san/co-so/{co_so_id}/bang-gia/{bang_gia_id}",
    response_model=s.BangGiaResponse,
    tags=["UC-18"],
)
def cap_nhat_bang_gia(
    co_so_id: int,
    bang_gia_id: int,
    data: s.BangGiaRequest,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    return service.cap_nhat_bang_gia(user.id, co_so_id, bang_gia_id, data)


@router.delete(
    "/chu-san/co-so/{co_so_id}/bang-gia/{bang_gia_id}",
    status_code=204,
    tags=["UC-18"],
)
def xoa_bang_gia(
    co_so_id: int,
    bang_gia_id: int,
    user: NguoiDung = Depends(chu_san_only),
    service: CoSoService = Depends(get_service),
):
    service.xoa_bang_gia(user.id, co_so_id, bang_gia_id)


@router.get("/admin/co-so", response_model=s.AdminCoSoListResponse, tags=["UC-25"])
def admin_danh_sach_co_so(
    trang_thai: TrangThaiCoSo | None = Query(default=None),
    tu_khoa: str | None = Query(default=None, max_length=150),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    _: NguoiDung = Depends(admin_only),
    service: CoSoService = Depends(get_service),
):
    return service.admin_danh_sach_co_so(
        trang_thai=trang_thai, tu_khoa=tu_khoa, page=page, page_size=page_size
    )


@router.patch(
    "/admin/co-so/{co_so_id}/duyet",
    response_model=s.ChuSanCoSoResponse,
    tags=["UC-25"],
)
def admin_duyet_co_so(
    co_so_id: int,
    data: s.AdminDuyetCoSoRequest,
    admin: NguoiDung = Depends(admin_only),
    service: CoSoService = Depends(get_service),
):
    return service.admin_duyet_co_so(admin.id, co_so_id, data)

