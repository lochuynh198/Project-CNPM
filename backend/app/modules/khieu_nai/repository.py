"""Tầng truy cập dữ liệu cho khiếu nại và ảnh bằng chứng."""
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.domain_enums import TrangThaiKhieuNai
from app.modules.dat_san.models import HoanTien
from app.modules.khieu_nai.models import AnhKhieuNai, KhieuNai
from app.modules.thong_bao.models import ThongBao


class KhieuNaiRepository:
    def __init__(self, db: Session):
        self.db = db

    def tim_theo_id(self, id_khieu_nai: int) -> KhieuNai | None:
        return self.db.get(KhieuNai, id_khieu_nai)

    def tim_theo_id_de_cap_nhat(self, id_khieu_nai: int) -> KhieuNai | None:
        stmt = select(KhieuNai).where(KhieuNai.id == id_khieu_nai).with_for_update()
        return self.db.scalar(stmt)

    def danh_sach_theo_nguoi_gui(self, id_nguoi_gui: int) -> list[KhieuNai]:
        stmt = (
            select(KhieuNai)
            .where(KhieuNai.id_nguoi_gui == id_nguoi_gui)
            .order_by(desc(KhieuNai.ngay_tao), desc(KhieuNai.id))
        )
        return list(self.db.scalars(stmt))

    def danh_sach_kanban(self, trang_thai: TrangThaiKhieuNai | None = None) -> list[KhieuNai]:
        stmt = select(KhieuNai).order_by(desc(KhieuNai.ngay_tao), desc(KhieuNai.id))
        if trang_thai is not None:
            stmt = stmt.where(KhieuNai.trang_thai == trang_thai)
        return list(self.db.scalars(stmt))

    def lay_anh(self, id_khieu_nai: int) -> list[str]:
        stmt = select(AnhKhieuNai.duong_dan).where(AnhKhieuNai.id_khieu_nai == id_khieu_nai)
        return list(self.db.scalars(stmt))

    def them_khieu_nai(self, kn: KhieuNai) -> KhieuNai:
        self.db.add(kn)
        return kn

    def them_anh(self, id_khieu_nai: int, paths: list[str]) -> None:
        for p in paths:
            cleaned = p.strip()
            if cleaned:
                self.db.add(AnhKhieuNai(id_khieu_nai=id_khieu_nai, duong_dan=cleaned))

    def them_thong_bao(self, tb: ThongBao) -> None:
        self.db.add(tb)

    def da_co_hoan_tien(self, id_khieu_nai: int) -> bool:
        stmt = select(HoanTien.id).where(HoanTien.id_khieu_nai == id_khieu_nai)
        return self.db.scalar(stmt) is not None

    def them_hoan_tien(self, ht: HoanTien) -> HoanTien:
        self.db.add(ht)
        return ht
