"""Controller cho điểm uy tín và đánh giá chéo (UC-15, UC-16)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.modules.tai_khoan.models import NguoiDung, VaiTro
from app.modules.uy_tin.schemas import (
    DanhGiaCongKhaiItem, TaoDanhGiaRequest, TongHopDanhGiaResponse, TongQuanUyTinResponse,
)
from app.modules.uy_tin.service import UyTinService

router = APIRouter(prefix="/api")

nguoi_choi_only = require_roles(VaiTro.NGUOI_CHOI)


def get_service(db: Session = Depends(get_db)) -> UyTinService:
    return UyTinService(db)


@router.get("/uy-tin/cua-toi", response_model=TongQuanUyTinResponse, tags=["UC-16"])
def xem_uy_tin_cua_toi(
    user: NguoiDung = Depends(nguoi_choi_only),
    service: UyTinService = Depends(get_service),
):
    return service.xem_uy_tin(user)


@router.post(
    "/keo/{id_keo}/danh-gia",
    status_code=201,
    response_model=DanhGiaCongKhaiItem,
    tags=["UC-15"],
)
def tao_danh_gia(
    id_keo: int,
    data: TaoDanhGiaRequest,
    user: NguoiDung = Depends(nguoi_choi_only),
    service: UyTinService = Depends(get_service),
):
    return service.tao_danh_gia(user, id_keo, data)


@router.get(
    "/nguoi-dung/{id_nguoi_dung}/danh-gia",
    response_model=TongHopDanhGiaResponse,
    tags=["UC-15"],
)
def xem_danh_gia_nguoi_dung(
    id_nguoi_dung: int,
    _: NguoiDung = Depends(get_current_user),
    service: UyTinService = Depends(get_service),
):
    return service.xem_danh_gia_nguoi_dung(id_nguoi_dung)
