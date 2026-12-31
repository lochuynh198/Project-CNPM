from datetime import datetime, time, timezone

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.domain_enums import LoaiSan, TrangThaiCoSo, TrangThaiDatSan, TrangThaiSanCon
from app.modules.co_so.models import (
    AnhCoSo,
    BangGia,
    CoSoSan,
    SanCon,
    TienIch,
    co_so_tien_ich,
)
from app.modules.dat_san.models import DatSan
from app.modules.tai_khoan.models import NguoiDung


class CoSoRepository:
    def __init__(self, db: Session):
        self.db = db

    def danh_sach_tien_ich(self) -> list[TienIch]:
        return list(self.db.scalars(select(TienIch).order_by(TienIch.id)))

    def tim_kiem_co_so(
        self,
        *,
        tu_khoa: str | None = None,
        quan_huyen: str | None = None,
        gia_tu: int | None = None,
        gia_den: int | None = None,
        khung_gio: time | None = None,
        tien_ich_ids: list[int] | None = None,
        vi_do: float | None = None,
        kinh_do: float | None = None,
        page: int = 1,
        page_size: int = 12,
    ) -> tuple[list[CoSoSan], int]:
        now = datetime.now(timezone.utc)
        filters = [CoSoSan.trang_thai == TrangThaiCoSo.DANG_HOAT_DONG]

        if tu_khoa:
            escaped = (
                tu_khoa.strip()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            kw = f"%{escaped}%"
            filters.append(
                or_(CoSoSan.ten.ilike(kw, escape="\\"), CoSoSan.dia_chi.ilike(kw, escape="\\"))
            )

        if quan_huyen:
            filters.append(CoSoSan.quan_huyen == quan_huyen.strip())

        if khung_gio is not None:
            filters.append(and_(CoSoSan.gio_mo <= khung_gio, CoSoSan.gio_dong > khung_gio))

        if gia_tu is not None or gia_den is not None:
            gia_hieu_luc = [
                BangGia.id_co_so == CoSoSan.id,
                BangGia.thoi_diem_hieu_luc <= now,
                or_(BangGia.hieu_luc_den.is_(None), BangGia.hieu_luc_den > now),
            ]
            if khung_gio is not None:
                gia_hieu_luc.append(
                    and_(BangGia.gio_bat_dau <= khung_gio, BangGia.gio_ket_thuc > khung_gio)
                )
            gia_thuc_te = BangGia.don_gia_co_ban * BangGia.he_so_gia
            if gia_tu is not None:
                gia_hieu_luc.append(gia_thuc_te >= gia_tu)
            if gia_den is not None:
                gia_hieu_luc.append(gia_thuc_te <= gia_den)
            filters.append(select(BangGia.id).where(*gia_hieu_luc).exists())

        if tien_ich_ids:
            unique_ids = list(dict.fromkeys(tien_ich_ids))
            matching_co_so = (
                select(co_so_tien_ich.c.id_co_so)
                .where(co_so_tien_ich.c.id_tien_ich.in_(unique_ids))
                .group_by(co_so_tien_ich.c.id_co_so)
                .having(func.count(func.distinct(co_so_tien_ich.c.id_tien_ich)) == len(unique_ids))
            )
            filters.append(CoSoSan.id.in_(matching_co_so))

        total = self.db.scalar(select(func.count()).select_from(CoSoSan).where(*filters)) or 0
        min_gia_subq = (
            select(func.min(BangGia.don_gia_co_ban * BangGia.he_so_gia))
            .where(
                BangGia.id_co_so == CoSoSan.id,
                BangGia.thoi_diem_hieu_luc <= now,
                or_(BangGia.hieu_luc_den.is_(None), BangGia.hieu_luc_den > now),
            )
            .correlate(CoSoSan)
            .scalar_subquery()
        )
        order_clauses = []
        if vi_do is not None and kinh_do is not None:
            dist_expr = func.pow(CoSoSan.vi_do - vi_do, 2) + func.pow(
                (CoSoSan.kinh_do - kinh_do) * func.cos(func.radians(vi_do)), 2
            )
            order_clauses.append(dist_expr.asc())
        order_clauses.extend([min_gia_subq.asc().nulls_last(), CoSoSan.id.asc()])

        stmt = (
            select(CoSoSan)
            .where(*filters)
            .order_by(*order_clauses)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt)), total

    def lay_co_so_hoat_dong(self, co_so_id: int) -> CoSoSan | None:
        return self.db.scalar(
            select(CoSoSan).where(
                CoSoSan.id == co_so_id,
                CoSoSan.trang_thai == TrangThaiCoSo.DANG_HOAT_DONG,
            )
        )

    def lay_anh_theo_co_so(self, co_so_ids: list[int]) -> dict[int, list[AnhCoSo]]:
        if not co_so_ids:
            return {}
        rows = self.db.scalars(
            select(AnhCoSo)
            .where(AnhCoSo.id_co_so.in_(co_so_ids))
            .order_by(AnhCoSo.thu_tu, AnhCoSo.id)
        )
        grouped: dict[int, list[AnhCoSo]] = {cid: [] for cid in co_so_ids}
        for row in rows:
            grouped[row.id_co_so].append(row)
        return grouped

    def lay_tien_ich_theo_co_so(self, co_so_ids: list[int]) -> dict[int, list[TienIch]]:
        if not co_so_ids:
            return {}
        rows = self.db.execute(
            select(co_so_tien_ich.c.id_co_so, TienIch)
            .join(TienIch, TienIch.id == co_so_tien_ich.c.id_tien_ich)
            .where(co_so_tien_ich.c.id_co_so.in_(co_so_ids))
            .order_by(TienIch.id)
        ).all()
        grouped: dict[int, list[TienIch]] = {cid: [] for cid in co_so_ids}
        for co_so_id, tien_ich in rows:
            grouped[co_so_id].append(tien_ich)
        return grouped

    def lay_san_con_theo_co_so(self, co_so_id: int) -> list[SanCon]:
        return list(
            self.db.scalars(
                select(SanCon).where(SanCon.id_co_so == co_so_id).order_by(SanCon.id)
            )
        )

    def lay_bang_gia_hieu_luc(self, co_so_ids: list[int]) -> dict[int, list[BangGia]]:
        if not co_so_ids:
            return {}
        now = datetime.now(timezone.utc)
        rows = self.db.scalars(
            select(BangGia)
            .where(
                BangGia.id_co_so.in_(co_so_ids),
                BangGia.thoi_diem_hieu_luc <= now,
                or_(BangGia.hieu_luc_den.is_(None), BangGia.hieu_luc_den > now),
            )
            .order_by(BangGia.loai_san, BangGia.loai_ngay, BangGia.gio_bat_dau)
        )
        grouped: dict[int, list[BangGia]] = {cid: [] for cid in co_so_ids}
        for row in rows:
            grouped[row.id_co_so].append(row)
        return grouped

    def danh_sach_co_so_cua_chu_san(self, chu_san_id: int) -> list[CoSoSan]:
        return list(
            self.db.scalars(
                select(CoSoSan)
                .where(CoSoSan.id_chu_san == chu_san_id)
                .order_by(CoSoSan.id.desc())
            )
        )

    def lay_co_so_theo_id(self, co_so_id: int) -> CoSoSan | None:
        return self.db.scalar(select(CoSoSan).where(CoSoSan.id == co_so_id))

    def lay_chu_san_theo_ids(self, chu_san_ids: list[int]) -> dict[int, NguoiDung]:
        if not chu_san_ids:
            return {}
        unique_ids = list(dict.fromkeys(chu_san_ids))
        rows = self.db.scalars(select(NguoiDung).where(NguoiDung.id.in_(unique_ids)))
        return {u.id: u for u in rows}

    def lay_san_con_theo_co_so_map(self, co_so_ids: list[int]) -> dict[int, list[SanCon]]:
        if not co_so_ids:
            return {}
        rows = self.db.scalars(
            select(SanCon).where(SanCon.id_co_so.in_(co_so_ids)).order_by(SanCon.id)
        )
        grouped: dict[int, list[SanCon]] = {cid: [] for cid in co_so_ids}
        for row in rows:
            grouped[row.id_co_so].append(row)
        return grouped

    def lay_san_con_theo_id(self, co_so_id: int, san_con_id: int) -> SanCon | None:
        return self.db.scalar(
            select(SanCon).where(SanCon.id == san_con_id, SanCon.id_co_so == co_so_id)
        )

    def dem_tien_ich_hop_le(self, tien_ich_ids: list[int]) -> int:
        if not tien_ich_ids:
            return 0
        unique_ids = list(dict.fromkeys(tien_ich_ids))
        return (
            self.db.scalar(
                select(func.count()).select_from(TienIch).where(TienIch.id.in_(unique_ids))
            )
            or 0
        )

    def tao_co_so(
        self,
        *,
        chu_san_id: int,
        ten: str,
        dia_chi: str,
        quan_huyen: str,
        vi_do,
        kinh_do,
        so_dien_thoai: str | None,
        mo_ta: str | None,
        gio_mo: time,
        gio_dong: time,
        duong_dan_gpkd: str,
        so_san_con: int,
        tien_ich_ids: list[int],
        anh_duong_dan: list[str],
    ) -> CoSoSan:
        co_so = CoSoSan(
            id_chu_san=chu_san_id,
            ten=ten,
            dia_chi=dia_chi,
            quan_huyen=quan_huyen,
            vi_do=vi_do,
            kinh_do=kinh_do,
            so_dien_thoai=so_dien_thoai,
            mo_ta=mo_ta,
            gio_mo=gio_mo,
            gio_dong=gio_dong,
            duong_dan_gpkd=duong_dan_gpkd,
            trang_thai=TrangThaiCoSo.CHO_DUYET,
        )
        self.db.add(co_so)
        self.db.flush()

        for idx, path in enumerate(anh_duong_dan, start=1):
            self.db.add(AnhCoSo(id_co_so=co_so.id, duong_dan=path.strip(), thu_tu=idx))

        unique_tien_ich = list(dict.fromkeys(tien_ich_ids))
        if unique_tien_ich:
            self.db.execute(
                co_so_tien_ich.insert(),
                [{"id_co_so": co_so.id, "id_tien_ich": tid} for tid in unique_tien_ich],
            )

        for idx in range(1, so_san_con + 1):
            self.db.add(
                SanCon(
                    id_co_so=co_so.id,
                    ten=f"Sân {idx}",
                    loai_san=LoaiSan.TIEU_CHUAN,
                    trang_thai=TrangThaiSanCon.HOAT_DONG,
                )
            )
        self.db.flush()
        return co_so

    def thay_the_tien_ich(self, co_so_id: int, tien_ich_ids: list[int]) -> None:
        self.db.execute(delete(co_so_tien_ich).where(co_so_tien_ich.c.id_co_so == co_so_id))
        unique_tien_ich = list(dict.fromkeys(tien_ich_ids))
        if unique_tien_ich:
            self.db.execute(
                co_so_tien_ich.insert(),
                [{"id_co_so": co_so_id, "id_tien_ich": tid} for tid in unique_tien_ich],
            )

    def thay_the_anh(self, co_so_id: int, anh_duong_dan: list[str]) -> None:
        self.db.execute(delete(AnhCoSo).where(AnhCoSo.id_co_so == co_so_id))
        for idx, path in enumerate(anh_duong_dan, start=1):
            self.db.add(AnhCoSo(id_co_so=co_so_id, duong_dan=path.strip(), thu_tu=idx))

    def kiem_tra_trung_ten_san_con(
        self, co_so_id: int, ten: str, exclude_id: int | None = None
    ) -> bool:
        filters = [SanCon.id_co_so == co_so_id, func.lower(SanCon.ten) == ten.lower()]
        if exclude_id is not None:
            filters.append(SanCon.id != exclude_id)
        return self.db.scalar(select(SanCon.id).where(*filters)) is not None

    def them_san_con(
        self, co_so_id: int, ten: str, loai_san: LoaiSan, mo_ta: str | None
    ) -> SanCon:
        san_con = SanCon(
            id_co_so=co_so_id,
            ten=ten,
            loai_san=loai_san,
            mo_ta=mo_ta,
            trang_thai=TrangThaiSanCon.HOAT_DONG,
        )
        self.db.add(san_con)
        self.db.flush()
        return san_con

    def co_lich_dat_sap_toi(self, san_con_id: int) -> bool:
        now = datetime.now(timezone.utc)
        trang_thai_da_chot = (TrangThaiDatSan.DA_COC, TrangThaiDatSan.DANG_DIEN_RA)
        return (
            self.db.scalar(
                select(DatSan.id).where(
                    DatSan.id_san_con == san_con_id,
                    DatSan.ket_thuc > now,
                    or_(
                        DatSan.trang_thai.in_(trang_thai_da_chot),
                        and_(
                            DatSan.trang_thai == TrangThaiDatSan.CHO_THANH_TOAN_COC,
                            DatSan.het_han_giu_cho > now,
                        ),
                    ),
                )
            )
            is not None
        )

    def lay_bang_gia_theo_id(self, co_so_id: int, bang_gia_id: int) -> BangGia | None:
        now = datetime.now(timezone.utc)
        return self.db.scalar(
            select(BangGia).where(
                BangGia.id == bang_gia_id,
                BangGia.id_co_so == co_so_id,
                or_(BangGia.hieu_luc_den.is_(None), BangGia.hieu_luc_den > now),
            )
        )

    def kiem_tra_chong_khung_gia(
        self,
        *,
        co_so_id: int,
        loai_san: LoaiSan,
        loai_ngay,
        gio_bat_dau: time,
        gio_ket_thuc: time,
        exclude_id: int | None = None,
    ) -> bool:
        now = datetime.now(timezone.utc)
        filters = [
            BangGia.id_co_so == co_so_id,
            BangGia.loai_san == loai_san,
            BangGia.loai_ngay == loai_ngay,
            BangGia.thoi_diem_hieu_luc <= now,
            or_(BangGia.hieu_luc_den.is_(None), BangGia.hieu_luc_den > now),
            BangGia.gio_bat_dau < gio_ket_thuc,
            BangGia.gio_ket_thuc > gio_bat_dau,
        ]
        if exclude_id is not None:
            filters.append(BangGia.id != exclude_id)
        return self.db.scalar(select(BangGia.id).where(*filters)) is not None

    def admin_danh_sach_co_so(
        self,
        *,
        trang_thai: TrangThaiCoSo | None = None,
        tu_khoa: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[CoSoSan], int]:
        filters = []
        if trang_thai is not None:
            filters.append(CoSoSan.trang_thai == trang_thai)
        if tu_khoa:
            escaped = (
                tu_khoa.strip()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            kw = f"%{escaped}%"
            filters.append(
                or_(CoSoSan.ten.ilike(kw, escape="\\"), CoSoSan.dia_chi.ilike(kw, escape="\\"))
            )

        total = self.db.scalar(select(func.count()).select_from(CoSoSan).where(*filters)) or 0
        order_col = (
            (CoSoSan.ngay_tao.asc(), CoSoSan.id.asc())
            if trang_thai == TrangThaiCoSo.CHO_DUYET
            else (CoSoSan.id.desc(),)
        )
        stmt = (
            select(CoSoSan)
            .where(*filters)
            .order_by(*order_col)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt)), total

