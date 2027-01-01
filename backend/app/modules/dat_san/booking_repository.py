from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.dat_san.models import DatSan, KhungGioDat


class DatSanBookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def them_dat_san(self, dat_san: DatSan) -> DatSan:
        self.db.add(dat_san)
        self.db.flush()
        return dat_san

    def them_khung_gio(self, khung_gio: list[KhungGioDat]) -> None:
        self.db.add_all(khung_gio)

    def lay_khung_gio(self, dat_san_id: int) -> list[KhungGioDat]:
        return list(
            self.db.scalars(
                select(KhungGioDat)
                .where(KhungGioDat.id_dat_san == dat_san_id)
                .order_by(KhungGioDat.ngay, KhungGioDat.gio_bat_dau)
            )
        )
