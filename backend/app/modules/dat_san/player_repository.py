"""Tầng truy cập dữ liệu cho lịch sử và hủy đặt sân phía Người chơi (UC-09, UC-10)."""
from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session

from app.core.domain_enums import (
    LoaiGiaoDich, TrangThaiDatSan, TrangThaiGiaoDich,
)
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan, GiaoDich, HoanTien, KhungGioDat
from app.modules.keo.models import Keo, ThanhVienKeo
from app.modules.tai_khoan.models import NguoiDung
from app.modules.thong_bao.models import ThongBao


class DatSanPlayerRepository:
    def __init__(self, db: Session):
        self.db = db

    def danh_sach_cua_toi(
        self,
        id_nguoi_dat: int,
        *,
        trang_thai: TrangThaiDatSan | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[DatSan], int]:
        filters = [DatSan.id_nguoi_dat == id_nguoi_dat]
        if trang_thai is not None:
            filters.append(DatSan.trang_thai == trang_thai)

        total = self.db.scalar(select(func.count()).select_from(DatSan).where(*filters)) or 0
        stmt = (
            select(DatSan)
            .where(*filters)
            .order_by(desc(DatSan.ngay_tao), desc(DatSan.id))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt)), int(total)

    def tim_theo_id(self, id_dat_san: int) -> DatSan | None:
        return self.db.get(DatSan, id_dat_san)

    def tim_keo_theo_dat_san_de_cap_nhat(self, id_dat_san: int) -> Keo | None:
        """Khóa Keo trước DatSan để thống nhất thứ tự khóa với xac_nhan_tiep_tuc, tránh deadlock."""
        stmt = (
            select(Keo)
            .where(Keo.id_dat_san == id_dat_san)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(stmt)

    def tim_theo_id_de_cap_nhat(self, id_dat_san: int) -> DatSan | None:
        stmt = (
            select(DatSan)
            .where(DatSan.id == id_dat_san)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(stmt)

    def tim_nguoi_dung_de_cap_nhat(self, user_id: int) -> NguoiDung | None:
        """Khóa dòng NguoiDung và nạp lại điểm uy tín mới nhất từ DB (populate_existing=True)."""
        stmt = (
            select(NguoiDung)
            .where(NguoiDung.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(stmt)

    def lay_thong_tin_san_map(self, san_con_ids: list[int]) -> dict[int, tuple[SanCon, CoSoSan]]:
        if not san_con_ids:
            return {}
        rows = self.db.execute(
            select(SanCon, CoSoSan)
            .join(CoSoSan, CoSoSan.id == SanCon.id_co_so)
            .where(SanCon.id.in_(set(san_con_ids)))
        ).all()
        return {sc.id: (sc, cs) for sc, cs in rows}

    def lay_keo_map(self, dat_san_ids: list[int]) -> dict[int, Keo]:
        if not dat_san_ids:
            return {}
        rows = self.db.scalars(select(Keo).where(Keo.id_dat_san.in_(set(dat_san_ids))))
        return {k.id_dat_san: k for k in rows}

    def lay_khung_gio(self, id_dat_san: int) -> list[KhungGioDat]:
        stmt = (
            select(KhungGioDat)
            .where(KhungGioDat.id_dat_san == id_dat_san)
            .order_by(KhungGioDat.ngay, KhungGioDat.gio_bat_dau)
        )
        return list(self.db.scalars(stmt))

    def giai_phong_khung_gio(self, id_dat_san: int) -> None:
        self.db.execute(
            update(KhungGioDat)
            .where(KhungGioDat.id_dat_san == id_dat_san, KhungGioDat.dang_giu.is_(True))
            .values(dang_giu=False)
        )

    def lay_giao_dich(self, id_dat_san: int) -> list[GiaoDich]:
        stmt = (
            select(GiaoDich)
            .where(GiaoDich.id_dat_san == id_dat_san)
            .order_by(GiaoDich.ngay_tao, GiaoDich.id)
        )
        return list(self.db.scalars(stmt))

    def lay_giao_dich_coc_thanh_cong(self, id_dat_san: int) -> GiaoDich | None:
        stmt = select(GiaoDich).where(
            GiaoDich.id_dat_san == id_dat_san,
            GiaoDich.loai.in_([LoaiGiaoDich.COC, LoaiGiaoDich.THANH_TOAN_DU]),
            GiaoDich.trang_thai == TrangThaiGiaoDich.THANH_CONG,
        )
        return self.db.scalar(stmt)

    def lay_hoan_tien_theo_dat_san(self, id_dat_san: int) -> list[HoanTien]:
        stmt = (
            select(HoanTien)
            .join(GiaoDich, GiaoDich.id == HoanTien.id_giao_dich)
            .where(GiaoDich.id_dat_san == id_dat_san)
            .order_by(HoanTien.ngay_tao, HoanTien.id)
        )
        return list(self.db.scalars(stmt))

    def da_co_hoan_tien_giao_dich(self, id_giao_dich: int) -> bool:
        return (
            self.db.scalar(select(HoanTien.id).where(HoanTien.id_giao_dich == id_giao_dich))
            is not None
        )

    def lay_thanh_vien_keo(self, id_keo: int) -> list[ThanhVienKeo]:
        return list(self.db.scalars(select(ThanhVienKeo).where(ThanhVienKeo.id_keo == id_keo)))

    def them_hoan_tien(self, ht: HoanTien) -> HoanTien:
        self.db.add(ht)
        return ht

    def them_thong_bao(self, tb: ThongBao) -> None:
        self.db.add(tb)
