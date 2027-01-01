"""Tầng truy cập dữ liệu cho kèo ghép trận (UC-12, UC-13, UC-14)."""
from datetime import date, time

from sqlalchemy import Date, Time, cast, desc, func, select
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import TrangThaiKeo, TrangThaiThanhVienKeo
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan
from app.modules.keo.models import Keo, ThanhVienKeo
from app.modules.tai_khoan.models import NguoiDung
from app.modules.thong_bao.models import ThongBao


class KeoRepository:
    def __init__(self, db: Session):
        self.db = db

    def danh_sach(
        self,
        *,
        trang_thai: TrangThaiKeo | None = None,
        ma_trinh_do: int | None = None,
        quan_huyen: str | None = None,
        ngay: date | None = None,
        gio_tu: time | None = None,
        gio_den: time | None = None,
        chi_phi_toi_da: int | None = None,
    ) -> list[Keo]:
        stmt = (
            select(Keo)
            .join(DatSan, DatSan.id == Keo.id_dat_san)
            .join(SanCon, SanCon.id == DatSan.id_san_con)
            .join(CoSoSan, CoSoSan.id == SanCon.id_co_so)
            .order_by(desc(Keo.ngay_tao), desc(Keo.id))
        )
        if trang_thai is not None:
            stmt = stmt.where(Keo.trang_thai == trang_thai)
            if trang_thai == TrangThaiKeo.DANG_TUYEN:
                stmt = stmt.where(DatSan.bat_dau > security.now_utc())
        if ma_trinh_do is not None:
            stmt = stmt.where(Keo.ma_trinh_do == ma_trinh_do)
        if quan_huyen:
            stmt = stmt.where(CoSoSan.quan_huyen == quan_huyen.strip())
        bat_dau_vn = func.timezone("Asia/Ho_Chi_Minh", DatSan.bat_dau)
        ket_thuc_vn = func.timezone("Asia/Ho_Chi_Minh", DatSan.ket_thuc)
        if ngay is not None:
            stmt = stmt.where(cast(bat_dau_vn, Date) == ngay)
        if gio_tu is not None:
            stmt = stmt.where(cast(bat_dau_vn, Time) >= gio_tu)
        if gio_den is not None:
            stmt = stmt.where(cast(ket_thuc_vn, Time) <= gio_den)
        if chi_phi_toi_da is not None:
            stmt = stmt.where(
                Keo.chi_phi_du_kien.is_not(None),
                Keo.chi_phi_du_kien <= chi_phi_toi_da,
            )
        return list(self.db.scalars(stmt))

    def danh_sach_da_tham_gia(
        self,
        id_nguoi_choi: int,
        *,
        trang_thai: TrangThaiKeo | None = None,
    ) -> list[Keo]:
        stmt = (
            select(Keo)
            .join(ThanhVienKeo, ThanhVienKeo.id_keo == Keo.id)
            .where(
                ThanhVienKeo.id_nguoi_choi == id_nguoi_choi,
                ThanhVienKeo.trang_thai == TrangThaiThanhVienKeo.THAM_GIA,
            )
            .order_by(desc(Keo.ngay_tao), desc(Keo.id))
        )
        if trang_thai is not None:
            stmt = stmt.where(Keo.trang_thai == trang_thai)
        return list(self.db.scalars(stmt))

    def lay_thong_tin_san_cho_keo(
        self, dat_san_ids: list[int]
    ) -> dict[int, tuple[DatSan, SanCon, CoSoSan]]:
        if not dat_san_ids:
            return {}
        rows = self.db.execute(
            select(DatSan, SanCon, CoSoSan)
            .join(SanCon, SanCon.id == DatSan.id_san_con)
            .join(CoSoSan, CoSoSan.id == SanCon.id_co_so)
            .where(DatSan.id.in_(dat_san_ids))
        ).all()
        return {ds.id: (ds, sc, cs) for ds, sc, cs in rows}

    def lay_nguoi_dung_map(self, user_ids: list[int]) -> dict[int, NguoiDung]:
        if not user_ids:
            return {}
        rows = self.db.scalars(select(NguoiDung).where(NguoiDung.id.in_(set(user_ids))))
        return {u.id: u for u in rows}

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

    def them_thong_bao(self, tb: ThongBao) -> None:
        self.db.add(tb)
