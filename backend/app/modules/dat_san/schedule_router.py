from datetime import date

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.dat_san.schedule_schemas import LichTrongResponse
from app.modules.dat_san.schedule_service import ScheduleService

router = APIRouter(prefix="/api")
BIGINT_MAX = 9_223_372_036_854_775_807


def get_service(db: Session = Depends(get_db)) -> ScheduleService:
    return ScheduleService(db)


@router.get(
    "/co-so/{co_so_id}/lich",
    response_model=LichTrongResponse,
    tags=["UC-06"],
)
def lay_lich_trong(
    co_so_id: int = Path(ge=1, le=BIGINT_MAX),
    ngay: date = Query(...),
    service: ScheduleService = Depends(get_service),
):
    return service.lay_lich(co_so_id, ngay)
