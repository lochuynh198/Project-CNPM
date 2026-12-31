from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.domain_enums import (
    TacNhanHuyKeo,
    TrangThaiKeo,
    TrangThaiThanhVienKeo,
)
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan
from app.modules.keo.models import Keo, ThanhVienKeo
from app.modules.khieu_nai.models import KhieuNai, LichSuKhoaTaiKhoan
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, TrinhDo, VaiTro
from app.modules.uy_tin.models import LichSuUyTin


class TaiKhoanRepository:
    def __init__(self, db: Session):
        self.db = db

    def tim_theo_email_de_cap_nhat(self, email: str) -> NguoiDung | None:
        # FOR UPDATE: đếm số lần sai chính xác khi có nhiều request đồng thời
        return self.db.scalar(select(NguoiDung).where(NguoiDung.email == email).with_for_update())

    def truong_bi_trung(self, *, bo_qua_id: int | None = None, **gia_tri: str) -> list[str]:
        trung = []
        for ten, value in gia_tri.items():
            column = getattr(NguoiDung, ten)
            stmt = select(NguoiDung.id).where(column == value)
            if bo_qua_id is not None:
                stmt = stmt.where(NguoiDung.id != bo_qua_id)
            if self.db.scalar(stmt.limit(1)) is not None:
                trung.append(ten)
        return trung

    def them(self, user: NguoiDung) -> None:
        self.db.add(user)

    def trinh_do(self, ma: int) -> TrinhDo | None:
        return self.db.get(TrinhDo, ma)

    def danh_sach_trinh_do(self) -> list[TrinhDo]:
        return list(self.db.scalars(select(TrinhDo).order_by(TrinhDo.ma.desc())))

    def tim_nguoi_dung_theo_id(self, user_id: int) -> NguoiDung | None:
        return self.db.get(NguoiDung, user_id)

    def tim_nguoi_dung_theo_id_de_cap_nhat(self, user_id: int) -> NguoiDung | None:
        return self.db.scalar(
            select(NguoiDung).where(NguoiDung.id == user_id).with_for_update()
        )

    def admin_danh_sach_nguoi_dung(
        self,
        *,
        tu_khoa: str | None = None,
        vai_tro: VaiTro | None = None,
        trang_thai: TrangThaiTaiKhoan | None = None,
        uy_tin_duoi_60: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[NguoiDung], int]:
        filters = []
        if tu_khoa:
            escaped = (
                tu_khoa.strip()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            kw = f"%{escaped}%"
            filters.append(
                or_(
                    NguoiDung.ten_hien_thi.ilike(kw, escape="\\"),
                    NguoiDung.email.ilike(kw, escape="\\"),
                    NguoiDung.so_dien_thoai.ilike(kw, escape="\\"),
                )
            )
        if vai_tro is not None:
            filters.append(NguoiDung.vai_tro == vai_tro)
        if trang_thai is not None:
            filters.append(NguoiDung.trang_thai == trang_thai)
        if uy_tin_duoi_60:
            filters.append(NguoiDung.vai_tro == VaiTro.NGUOI_CHOI)
            filters.append(NguoiDung.diem_uy_tin < 60)

        total = self.db.scalar(select(func.count()).select_from(NguoiDung).where(*filters)) or 0
        stmt = (
            select(NguoiDung)
            .where(*filters)
            .order_by(NguoiDung.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt)), total

    def lay_chi_tiet_nguoi_dung_admin(self, user_id: int) -> dict:
        lich_su_uy_tin = list(
            self.db.scalars(
                select(LichSuUyTin)
                .where(LichSuUyTin.id_nguoi_dung == user_id)
                .order_by(LichSuUyTin.ngay_tao.desc(), LichSuUyTin.id.desc())
                .limit(20)
            )
        )
        lich_su_khoa = list(
            self.db.scalars(
                select(LichSuKhoaTaiKhoan)
                .where(LichSuKhoaTaiKhoan.id_nguoi_dung == user_id)
                .order_by(LichSuKhoaTaiKhoan.ngay_tao.desc(), LichSuKhoaTaiKhoan.id.desc())
                .limit(20)
            )
        )
        dat_san_rows = self.db.execute(
            select(DatSan, SanCon.ten, CoSoSan.ten)
            .join(SanCon, SanCon.id == DatSan.id_san_con)
            .join(CoSoSan, CoSoSan.id == SanCon.id_co_so)
            .where(DatSan.id_nguoi_dat == user_id)
            .order_by(DatSan.ngay_tao.desc(), DatSan.id.desc())
            .limit(20)
        ).all()
        lich_su_dat_san = [
            {
                "id": ds.id,
                "ma_dat_san": ds.ma_dat_san,
                "mo_ta": f"{ten_co_so} - {ten_san}",
                "trang_thai": ds.trang_thai,
                "ngay_tao": ds.ngay_tao,
            }
            for ds, ten_san, ten_co_so in dat_san_rows
        ]
        keo_rows = self.db.execute(
            select(Keo)
            .join(ThanhVienKeo, ThanhVienKeo.id_keo == Keo.id)
            .where(ThanhVienKeo.id_nguoi_choi == user_id)
            .order_by(Keo.ngay_tao.desc(), Keo.id.desc())
            .limit(20)
        ).scalars()
        lich_su_keo = [
            {
                "id": k.id,
                "mo_ta": k.tom_tat or f"Kèo #{k.id}",
                "trang_thai": k.trang_thai,
                "ngay_tao": k.ngay_tao,
            }
            for k in keo_rows
        ]
        so_lan_bi_khieu_nai = (
            self.db.scalar(
                select(func.count())
                .select_from(KhieuNai)
                .join(DatSan, DatSan.id == KhieuNai.id_dat_san)
                .where(DatSan.id_nguoi_dat == user_id)
            )
            or 0
        )
        return {
            "lich_su_uy_tin": lich_su_uy_tin,
            "lich_su_khoa": lich_su_khoa,
            "lich_su_dat_san": lich_su_dat_san,
            "lich_su_keo": lich_su_keo,
            "so_lan_bi_khieu_nai": so_lan_bi_khieu_nai,
        }

    def huy_tham_gia_keo_chua_dien_ra(self, user_id: int, now: datetime) -> None:
        rows = self.db.execute(
            select(ThanhVienKeo, Keo)
            .join(Keo, Keo.id == ThanhVienKeo.id_keo)
            .where(
                ThanhVienKeo.id_nguoi_choi == user_id,
                ThanhVienKeo.trang_thai == TrangThaiThanhVienKeo.THAM_GIA,
                Keo.trang_thai.in_([TrangThaiKeo.DANG_TUYEN, TrangThaiKeo.DA_DU_NGUOI]),
            )
        ).all()
        for tv, keo in rows:
            tv.trang_thai = TrangThaiThanhVienKeo.DA_RUT
            tv.thoi_diem_rut = now
            if keo.id_nguoi_tao == user_id:
                keo.trang_thai = TrangThaiKeo.DA_HUY
                keo.huy_boi = TacNhanHuyKeo.HE_THONG
                keo.thoi_diem_huy = now
            elif keo.trang_thai == TrangThaiKeo.DA_DU_NGUOI:
                keo.trang_thai = TrangThaiKeo.DANG_TUYEN
