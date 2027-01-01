"""Controller cho lịch sử đặt sân (UC-09) và hủy đặt sân phía Người chơi (UC-10)."""
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.domain_enums import TrangThaiDatSan
from app.modules.dat_san.player_schemas import (
    ChiTietDatSanPlayerResponse, HuyDatSanPlayerRequest, HuyDatSanPlayerResponse,
    LichSuDatSanListResponse,
)
from app.modules.dat_san.player_service import DatSanPlayerService
from app.modules.tai_khoan.models import NguoiDung, VaiTro

router = APIRouter(prefix="/api/dat-san")

nguoi_choi_only = require_roles(VaiTro.NGUOI_CHOI)
MAX_INT64 = 9_223_372_036_854_775_807


def get_service(db: Session = Depends(get_db)) -> DatSanPlayerService:
    return DatSanPlayerService(db)


@router.get("/cua-toi", response_model=LichSuDatSanListResponse, tags=["UC-09"])
def danh_sach_dat_san_cua_toi(
    trang_thai: TrangThaiDatSan | None = Query(default=None),
    page: int = Query(default=1, ge=1, le=100_000),
    page_size: int = Query(default=20, ge=1, le=50),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: DatSanPlayerService = Depends(get_service),
):
    return service.danh_sach_cua_toi(
        user, trang_thai=trang_thai, page=page, page_size=page_size
    )


@router.get(
    "/cua-toi/{id_dat_san}",
    response_model=ChiTietDatSanPlayerResponse,
    tags=["UC-09"],
)
def chi_tiet_dat_san_cua_toi(
    id_dat_san: int = Path(..., ge=1, le=MAX_INT64),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: DatSanPlayerService = Depends(get_service),
):
    return service.chi_tiet_cua_toi(user, id_dat_san)


@router.post(
    "/{id_dat_san}/huy",
    response_model=HuyDatSanPlayerResponse,
    tags=["UC-10"],
)
def huy_dat_san_nguoi_choi(
    id_dat_san: int = Path(..., ge=1, le=MAX_INT64),
    data: HuyDatSanPlayerRequest | None = None,
    user: NguoiDung = Depends(nguoi_choi_only),
    service: DatSanPlayerService = Depends(get_service),
):
    return service.huy_dat_san(user, id_dat_san, data)
