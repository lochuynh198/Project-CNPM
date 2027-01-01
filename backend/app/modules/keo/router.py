"""Controller cho sàn ghép kèo (UC-12, UC-13, UC-14)."""
from datetime import date, time

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.domain_enums import TrangThaiKeo
from app.modules.keo.schemas import (
    HuyKeoRequest, KeoChiTietResponse, KeoResponse, RutKeoResponse, TaoKeoRequest,
    XacNhanTiepTucRequest,
)
from app.modules.keo.service import KeoService
from app.modules.tai_khoan.models import NguoiDung, VaiTro

router = APIRouter(prefix="/api/keo")

nguoi_choi_only = require_roles(VaiTro.NGUOI_CHOI)
MAX_INT32 = 2_147_483_647
MAX_INT64 = 9_223_372_036_854_775_807


def get_service(db: Session = Depends(get_db)) -> KeoService:
    return KeoService(db)


@router.get("", response_model=list[KeoResponse], tags=["UC-12", "UC-13"])
def danh_sach_keo(
    trang_thai: TrangThaiKeo | None = Query(default=None),
    ma_trinh_do: int | None = Query(default=None, ge=1, le=14),
    quan_huyen: str | None = Query(default=None, max_length=100),
    ngay: date | None = Query(default=None),
    gio_tu: time | None = Query(default=None),
    gio_den: time | None = Query(default=None),
    chi_phi_toi_da: int | None = Query(default=None, ge=0, le=MAX_INT32),
    service: KeoService = Depends(get_service),
):
    return service.danh_sach_keo(
        trang_thai=trang_thai,
        ma_trinh_do=ma_trinh_do,
        quan_huyen=quan_huyen,
        ngay=ngay,
        gio_tu=gio_tu,
        gio_den=gio_den,
        chi_phi_toi_da=chi_phi_toi_da,
    )


@router.get("/cua-toi", response_model=list[KeoResponse], tags=["UC-14"])
def danh_sach_keo_cua_toi(
    trang_thai: TrangThaiKeo | None = Query(default=None),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KeoService = Depends(get_service),
):
    return service.danh_sach_keo_cua_toi(user, trang_thai=trang_thai)


@router.get("/{id_keo}", response_model=KeoChiTietResponse, tags=["UC-12", "UC-13"])
def chi_tiet_keo(
    id_keo: int = Path(..., ge=1, le=MAX_INT64),
    service: KeoService = Depends(get_service),
):
    return service.chi_tiet_keo(id_keo)


@router.post("", status_code=201, response_model=KeoChiTietResponse, tags=["UC-12"])
def tao_keo(
    data: TaoKeoRequest,
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KeoService = Depends(get_service),
):
    return service.tao_keo(user, data)


@router.post("/{id_keo}/huy", response_model=KeoChiTietResponse, tags=["UC-12"])
def huy_keo(
    id_keo: int = Path(..., ge=1, le=MAX_INT64),
    data: HuyKeoRequest | None = None,
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KeoService = Depends(get_service),
):
    return service.huy_keo(user, id_keo, data)


@router.post("/{id_keo}/tham-gia", response_model=KeoChiTietResponse, tags=["UC-13"])
def tham_gia_keo(
    id_keo: int = Path(..., ge=1, le=MAX_INT64),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KeoService = Depends(get_service),
):
    return service.tham_gia_keo(user, id_keo)


@router.post("/{id_keo}/rut", response_model=RutKeoResponse, tags=["UC-14"])
def rut_keo(
    id_keo: int = Path(..., ge=1, le=MAX_INT64),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KeoService = Depends(get_service),
):
    return service.rut_keo(user, id_keo)


@router.post("/{id_keo}/xac-nhan-tiep-tuc", response_model=KeoChiTietResponse, tags=["UC-14"])
def xac_nhan_tiep_tuc(
    data: XacNhanTiepTucRequest,
    id_keo: int = Path(..., ge=1, le=MAX_INT64),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: KeoService = Depends(get_service),
):
    return service.xac_nhan_tiep_tuc(user, id_keo, data)
