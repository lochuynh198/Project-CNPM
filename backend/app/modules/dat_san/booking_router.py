from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.modules.dat_san.booking_schemas import DatSanHoldResponse, TaoDatSanRequest
from app.modules.dat_san.booking_service import DatSanBookingService
from app.modules.tai_khoan.models import NguoiDung, VaiTro

router = APIRouter(prefix="/api/co-so")
nguoi_choi_only = require_roles(VaiTro.NGUOI_CHOI)
BIGINT_MAX = 9_223_372_036_854_775_807


def get_service(db: Session = Depends(get_db)) -> DatSanBookingService:
    return DatSanBookingService(db)


@router.post(
    "/{co_so_id}/dat-san",
    status_code=201,
    response_model=DatSanHoldResponse,
    tags=["UC-07"],
)
def tao_dat_san(
    data: TaoDatSanRequest,
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    user: NguoiDung = Depends(nguoi_choi_only),
    service: DatSanBookingService = Depends(get_service),
):
    return service.tao_dat_san(user, co_so_id, data)
