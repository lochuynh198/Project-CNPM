from datetime import date, datetime, time

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.domain_enums import (
    LoaiNgay,
    TrangThaiCoSo,
    TrangThaiDatSan,
)
from app.modules.co_so.models import BangGia, CoSoSan, NgayLe, SanCon
from app.modules.dat_san.models import DatSan, KhungGioDat


class ScheduleRepository:
    def __init__(self, db: Session):
        self.db = db

    def lay_co_so_hoat_dong(self, co_so_id: int) -> CoSoSan | None:
        return self.db.scalar(
            select(CoSoSan).where(
                CoSoSan.id == co_so_id,
                CoSoSan.trang_thai == TrangThaiCoSo.DANG_HOAT_DONG,
            )
        )

    def lay_san_con(self, co_so_id: int) -> list[SanCon]:
        return list(
            self.db.scalars(
                select(SanCon).where(SanCon.id_co_so == co_so_id).order_by(SanCon.id)
            )
        )

    def lay_loai_ngay(self, ngay: date) -> LoaiNgay:
        if ngay.weekday() >= 5 or self.db.get(NgayLe, ngay) is not None:
            return LoaiNgay.CUOI_TUAN
        return LoaiNgay.NGAY_THUONG

    def lay_bang_gia_hieu_luc(
        self, co_so_id: int, loai_ngay: LoaiNgay, now: datetime
    ) -> list[BangGia]:
        return list(
            self.db.scalars(
                select(BangGia)
                .where(
                    BangGia.id_co_so == co_so_id,
                    BangGia.loai_ngay == loai_ngay,
                    BangGia.thoi_diem_hieu_luc <= now,
                    or_(BangGia.hieu_luc_den.is_(None), BangGia.hieu_luc_den > now),
                )
                .order_by(BangGia.loai_san, BangGia.gio_bat_dau)
            )
        )

    def lay_trang_thai_khung_gio(
        self, san_con_ids: list[int], ngay: date, now: datetime
    ) -> dict[tuple[int, time], str]:
        if not san_con_ids:
            return {}
        trang_thai_dat_san_con_hieu_luc = or_(
            DatSan.trang_thai.in_(
                [TrangThaiDatSan.DA_COC, TrangThaiDatSan.DANG_DIEN_RA]
            ),
            and_(
                DatSan.trang_thai == TrangThaiDatSan.CHO_THANH_TOAN_COC,
                DatSan.het_han_giu_cho > now,
            ),
        )
        rows = self.db.execute(
            select(KhungGioDat, DatSan.trang_thai)
            .join(DatSan, DatSan.id == KhungGioDat.id_dat_san)
            .where(
                KhungGioDat.id_san_con.in_(san_con_ids),
                KhungGioDat.ngay == ngay,
                KhungGioDat.dang_giu.is_(True),
                trang_thai_dat_san_con_hieu_luc,
            )
        )
        return {
            (slot.id_san_con, slot.gio_bat_dau): (
                "DANG_GIU"
                if status == TrangThaiDatSan.CHO_THANH_TOAN_COC
                else "DA_DAT"
            )
            for slot, status in rows
        }
