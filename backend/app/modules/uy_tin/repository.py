"""Tầng truy cập dữ liệu cho lịch sử uy tín và đánh giá chéo."""
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.domain_enums import LyDoUyTin
from app.modules.keo.models import DanhGia
from app.modules.uy_tin.models import LichSuUyTin


class UyTinRepository:
    def __init__(self, db: Session):
        self.db = db

    def lay_lich_su(self, id_nguoi_dung: int, limit: int = 50) -> list[LichSuUyTin]:
        stmt = (
            select(LichSuUyTin)
            .where(LichSuUyTin.id_nguoi_dung == id_nguoi_dung)
            .order_by(desc(LichSuUyTin.ngay_tao), desc(LichSuUyTin.id))
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def da_co_bien_dong(
        self,
        id_nguoi_dung: int,
        ly_do: LyDoUyTin,
        *,
        id_dat_san: int | None = None,
        id_keo: int | None = None,
        id_khieu_nai: int | None = None,
    ) -> bool:
        stmt = select(LichSuUyTin.id).where(
            LichSuUyTin.id_nguoi_dung == id_nguoi_dung,
            LichSuUyTin.ly_do == ly_do,
        )
        if id_dat_san is not None:
            stmt = stmt.where(LichSuUyTin.id_dat_san == id_dat_san)
        if id_keo is not None:
            stmt = stmt.where(LichSuUyTin.id_keo == id_keo)
        if id_khieu_nai is not None:
            stmt = stmt.where(LichSuUyTin.id_khieu_nai == id_khieu_nai)
        return self.db.scalar(stmt) is not None

    def them_lich_su(self, record: LichSuUyTin) -> LichSuUyTin:
        self.db.add(record)
        return record

    def da_danh_gia(
        self, id_keo: int, id_nguoi_danh_gia: int, id_nguoi_duoc_danh_gia: int
    ) -> bool:
        stmt = select(DanhGia.id).where(
            DanhGia.id_keo == id_keo,
            DanhGia.id_nguoi_danh_gia == id_nguoi_danh_gia,
            DanhGia.id_nguoi_duoc_danh_gia == id_nguoi_duoc_danh_gia,
        )
        return self.db.scalar(stmt) is not None

    def them_danh_gia(self, danh_gia: DanhGia) -> DanhGia:
        self.db.add(danh_gia)
        return danh_gia

    def lay_danh_gia_nhan_duoc(self, id_nguoi_dung: int) -> list[DanhGia]:
        stmt = (
            select(DanhGia)
            .where(DanhGia.id_nguoi_duoc_danh_gia == id_nguoi_dung)
            .order_by(desc(DanhGia.ngay_tao), desc(DanhGia.id))
        )
        return list(self.db.scalars(stmt))

    def lay_danh_gia_trong_keo(self, id_keo: int, id_nguoi_duoc_danh_gia: int) -> list[DanhGia]:
        stmt = select(DanhGia).where(
            DanhGia.id_keo == id_keo,
            DanhGia.id_nguoi_duoc_danh_gia == id_nguoi_duoc_danh_gia,
        )
        return list(self.db.scalars(stmt))

    def lay_bien_dong_danh_gia_trong_keo(
        self, id_nguoi_dung: int, id_keo: int
    ) -> LichSuUyTin | None:
        stmt = select(LichSuUyTin).where(
            LichSuUyTin.id_nguoi_dung == id_nguoi_dung,
            LichSuUyTin.id_keo == id_keo,
            LichSuUyTin.ly_do.in_([LyDoUyTin.DANH_GIA_TOT, LyDoUyTin.DANH_GIA_THAP]),
        )
        return self.db.scalar(stmt)
