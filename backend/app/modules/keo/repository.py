"""Tầng truy cập dữ liệu cho kèo ghép trận (UC-12, UC-13, UC-14)."""
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.domain_enums import TrangThaiKeo, TrangThaiThanhVienKeo
from app.modules.keo.models import Keo, ThanhVienKeo


class KeoRepository:
    def __init__(self, db: Session):
        self.db = db

    def danh_sach(
        self,
        *,
        trang_thai: TrangThaiKeo | None = None,
        ma_trinh_do: int | None = None,
    ) -> list[Keo]:
        stmt = select(Keo).order_by(desc(Keo.ngay_tao), desc(Keo.id))
        if trang_thai is not None:
            stmt = stmt.where(Keo.trang_thai == trang_thai)
        if ma_trinh_do is not None:
            stmt = stmt.where(Keo.ma_trinh_do == ma_trinh_do)
        return list(self.db.scalars(stmt))

    def tim_theo_id(self, id_keo: int) -> Keo | None:
        return self.db.get(Keo, id_keo)

    def tim_theo_id_de_cap_nhat(self, id_keo: int) -> Keo | None:
        stmt = select(Keo).where(Keo.id == id_keo).with_for_update()
        return self.db.scalar(stmt)

    def tim_theo_dat_san(self, id_dat_san: int) -> Keo | None:
        stmt = select(Keo).where(Keo.id_dat_san == id_dat_san)
        return self.db.scalar(stmt)

    def dem_thanh_vien_tham_gia(self, id_keo: int) -> int:
        stmt = select(func.count()).select_from(ThanhVienKeo).where(
            ThanhVienKeo.id_keo == id_keo,
            ThanhVienKeo.trang_thai == TrangThaiThanhVienKeo.THAM_GIA,
        )
        return int(self.db.scalar(stmt) or 0)

    def lay_thanh_vien(self, id_keo: int, id_nguoi_choi: int) -> ThanhVienKeo | None:
        return self.db.get(ThanhVienKeo, (id_keo, id_nguoi_choi))

    def danh_sach_thanh_vien(self, id_keo: int) -> list[ThanhVienKeo]:
        stmt = (
            select(ThanhVienKeo)
            .where(ThanhVienKeo.id_keo == id_keo)
            .order_by(ThanhVienKeo.thoi_diem_tham_gia)
        )
        return list(self.db.scalars(stmt))

    def them_keo(self, keo: Keo) -> Keo:
        self.db.add(keo)
        return keo

    def them_thanh_vien(self, tv: ThanhVienKeo) -> ThanhVienKeo:
        self.db.add(tv)
        return tv
