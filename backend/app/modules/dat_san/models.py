from datetime import date, datetime, time

from sqlalchemy import (
    BigInteger, Boolean, CHAR, CheckConstraint, Date, DateTime, Enum, ForeignKey,
    Identity, Index, Integer, SmallInteger, String, Time, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.domain_enums import (
    DiemDanh, KenhHoanTien, LoaiDatSan, LoaiGiaoDich, LyDoHoanTien,
    PhuongThucThanhToan, TacNhanHuyDatSan, TrangThaiDatSan, TrangThaiGiaoDich,
    TrangThaiHoanTien,
)


class DatSan(Base):
    __tablename__ = "dat_san"
    __table_args__ = (
        CheckConstraint("bat_dau < ket_thuc", name="ck_dat_san_thoi_gian"),
        CheckConstraint(
            "tong_tien > 0 AND tong_tien % 1000 = 0", name="ck_dat_san_tong_tien"
        ),
        CheckConstraint("tien_coc * 2 = tong_tien", name="ck_dat_san_tien_coc"),
        CheckConstraint(
            "loai_dat <> 'TRUC_TUYEN' OR id_nguoi_dat IS NOT NULL",
            name="ck_dat_san_truc_tuyen_nguoi_dat",
        ),
        CheckConstraint(
            "loai_dat <> 'TAI_CHO' OR id_nguoi_dat IS NOT NULL "
            "OR (ten_khach IS NOT NULL AND sdt_khach IS NOT NULL)",
            name="ck_dat_san_tai_cho_khach",
        ),
        CheckConstraint(
            "sdt_khach IS NULL OR sdt_khach ~ '^[0-9]{10}$'",
            name="ck_dat_san_sdt_khach",
        ),
        CheckConstraint(
            "trang_thai <> 'CHO_THANH_TOAN_COC' OR het_han_giu_cho IS NOT NULL",
            name="ck_dat_san_han_giu_cho",
        ),
        CheckConstraint(
            "trang_thai <> 'DA_HUY' OR "
            "(huy_boi IS NOT NULL AND thoi_diem_huy IS NOT NULL)",
            name="ck_dat_san_thong_tin_huy",
        ),
        CheckConstraint(
            "huy_boi <> 'CHU_SAN' OR ly_do_huy IS NOT NULL",
            name="ck_dat_san_ly_do_chu_san_huy",
        ),
        CheckConstraint(
            "diem_danh IS NOT NULL OR thoi_diem_diem_danh IS NULL",
            name="ck_dat_san_thoi_diem_diem_danh",
        ),
        Index("ix_dat_san_nguoi_dat", "id_nguoi_dat"),
        Index("ix_dat_san_san_con_bat_dau", "id_san_con", "bat_dau"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    ma_dat_san: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    id_nguoi_dat: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"))
    ten_khach: Mapped[str | None] = mapped_column(String(100))
    sdt_khach: Mapped[str | None] = mapped_column(CHAR(10))
    id_san_con: Mapped[int] = mapped_column(ForeignKey("san_con.id"), nullable=False)
    loai_dat: Mapped[LoaiDatSan] = mapped_column(
        Enum(LoaiDatSan, name="loai_dat_san"), nullable=False
    )
    bat_dau: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ket_thuc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tong_tien: Mapped[int] = mapped_column(Integer, nullable=False)
    tien_coc: Mapped[int] = mapped_column(Integer, nullable=False)
    trang_thai: Mapped[TrangThaiDatSan] = mapped_column(
        Enum(TrangThaiDatSan, name="trang_thai_dat_san"), nullable=False
    )
    het_han_giu_cho: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    huy_boi: Mapped[TacNhanHuyDatSan | None] = mapped_column(
        Enum(TacNhanHuyDatSan, name="tac_nhan_huy_dat_san")
    )
    ly_do_huy: Mapped[str | None] = mapped_column(String(500))
    thoi_diem_huy: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    diem_danh: Mapped[DiemDanh | None] = mapped_column(Enum(DiemDanh, name="diem_danh"))
    thoi_diem_diem_danh: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class KhungGioDat(Base):
    __tablename__ = "khung_gio_dat"
    __table_args__ = (
        CheckConstraint(
            "gio_bat_dau >= TIME '05:00' AND gio_bat_dau <= TIME '21:30'",
            name="ck_khung_gio_gio_mo_cua",
        ),
        CheckConstraint(
            "EXTRACT(MINUTE FROM gio_bat_dau) IN (0, 30) "
            "AND EXTRACT(SECOND FROM gio_bat_dau) = 0",
            name="ck_khung_gio_block_30_phut",
        ),
        CheckConstraint("don_gia > 0 AND don_gia % 1000 = 0", name="ck_khung_gio_don_gia"),
        Index(
            "uq_khung_gio_dat_slot_dang_giu",
            "id_san_con",
            "ngay",
            "gio_bat_dau",
            unique=True,
            postgresql_where=text("dang_giu"),
        ),
        Index("ix_khung_gio_dat_don", "id_dat_san"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_dat_san: Mapped[int] = mapped_column(ForeignKey("dat_san.id"), nullable=False)
    id_san_con: Mapped[int] = mapped_column(ForeignKey("san_con.id"), nullable=False)
    ngay: Mapped[date] = mapped_column(Date, nullable=False)
    gio_bat_dau: Mapped[time] = mapped_column(Time, nullable=False)
    don_gia: Mapped[int] = mapped_column(Integer, nullable=False)
    dang_giu: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class GiaoDich(Base):
    __tablename__ = "giao_dich"
    __table_args__ = (
        CheckConstraint("so_tien > 0", name="ck_giao_dich_so_tien"),
        CheckConstraint(
            "loai <> 'COC' OR phuong_thuc <> 'TIEN_MAT_TAI_QUAY'",
            name="ck_giao_dich_coc_khong_tien_mat",
        ),
        CheckConstraint(
            "loai <> 'THANH_TOAN_DU' OR phuong_thuc = 'TIEN_MAT_TAI_QUAY'",
            name="ck_giao_dich_thanh_toan_du_tien_mat",
        ),
        CheckConstraint(
            "trang_thai <> 'THANH_CONG' OR thoi_diem_thanh_toan IS NOT NULL",
            name="ck_giao_dich_thoi_diem_thanh_toan",
        ),
        Index(
            "uq_giao_dich_ma_vnpay_not_null",
            "ma_vnpay",
            unique=True,
            postgresql_where=text("ma_vnpay IS NOT NULL"),
        ),
        Index("ix_giao_dich_dat_san", "id_dat_san"),
        Index(
            "uq_giao_dich_dat_san_coc_thanh_cong",
            "id_dat_san",
            unique=True,
            postgresql_where=text("loai = 'COC' AND trang_thai = 'THANH_CONG'"),
        ),
        Index(
            "uq_giao_dich_dat_san_thu_con_lai_thanh_cong",
            "id_dat_san",
            unique=True,
            postgresql_where=text(
                "loai = 'THU_CON_LAI' AND trang_thai = 'THANH_CONG'"
            ),
        ),
        Index(
            "uq_giao_dich_dat_san_thanh_toan_du_thanh_cong",
            "id_dat_san",
            unique=True,
            postgresql_where=text(
                "loai = 'THANH_TOAN_DU' AND trang_thai = 'THANH_CONG'"
            ),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_dat_san: Mapped[int] = mapped_column(ForeignKey("dat_san.id"), nullable=False)
    loai: Mapped[LoaiGiaoDich] = mapped_column(
        Enum(LoaiGiaoDich, name="loai_giao_dich"), nullable=False
    )
    phuong_thuc: Mapped[PhuongThucThanhToan] = mapped_column(
        Enum(PhuongThucThanhToan, name="phuong_thuc_thanh_toan"), nullable=False
    )
    so_tien: Mapped[int] = mapped_column(Integer, nullable=False)
    ma_vnpay: Mapped[str | None] = mapped_column(String(40))
    ma_phan_hoi: Mapped[str | None] = mapped_column(String(5))
    trang_thai: Mapped[TrangThaiGiaoDich] = mapped_column(
        Enum(TrangThaiGiaoDich, name="trang_thai_giao_dich"), nullable=False
    )
    thoi_diem_thanh_toan: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class HoanTien(Base):
    __tablename__ = "hoan_tien"
    __table_args__ = (
        CheckConstraint(
            "id_giao_dich IS NOT NULL OR id_khieu_nai IS NOT NULL",
            name="ck_hoan_tien_nguon",
        ),
        CheckConstraint("so_tien > 0", name="ck_hoan_tien_so_tien"),
        CheckConstraint(
            "kenh <> 'CHUYEN_KHOAN_THU_CONG' OR trang_thai <> 'THANH_CONG' "
            "OR duong_dan_bien_lai IS NOT NULL",
            name="ck_hoan_tien_bien_lai",
        ),
        CheckConstraint(
            "trang_thai <> 'THANH_CONG' OR thoi_diem_hoan IS NOT NULL",
            name="ck_hoan_tien_thoi_diem",
        ),
        Index(
            "uq_hoan_tien_giao_dich_not_null",
            "id_giao_dich",
            unique=True,
            postgresql_where=text("id_giao_dich IS NOT NULL"),
        ),
        Index(
            "uq_hoan_tien_khieu_nai_not_null",
            "id_khieu_nai",
            unique=True,
            postgresql_where=text("id_khieu_nai IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_giao_dich: Mapped[int | None] = mapped_column(ForeignKey("giao_dich.id"))
    id_khieu_nai: Mapped[int | None] = mapped_column(ForeignKey("khieu_nai.id"))
    id_admin_xu_ly: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"))
    so_tien: Mapped[int] = mapped_column(Integer, nullable=False)
    ly_do: Mapped[LyDoHoanTien] = mapped_column(
        Enum(LyDoHoanTien, name="ly_do_hoan_tien"), nullable=False
    )
    kenh: Mapped[KenhHoanTien] = mapped_column(
        Enum(KenhHoanTien, name="kenh_hoan_tien"),
        nullable=False,
        server_default=KenhHoanTien.VNPAY.value,
    )
    trang_thai: Mapped[TrangThaiHoanTien] = mapped_column(
        Enum(TrangThaiHoanTien, name="trang_thai_hoan_tien"), nullable=False
    )
    ma_hoan_vnpay: Mapped[str | None] = mapped_column(String(40))
    duong_dan_bien_lai: Mapped[str | None] = mapped_column(String(300))
    thoi_diem_hoan: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
