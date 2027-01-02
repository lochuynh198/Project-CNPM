from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    BigInteger, CheckConstraint, Date, DateTime, Enum, ForeignKey, Identity,
    Numeric, SmallInteger, String, Table, Text, Time, UniqueConstraint, Column, text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.domain_enums import LoaiNgay, LoaiSan, TrangThaiCoSo, TrangThaiSanCon


co_so_tien_ich = Table(
    "co_so_tien_ich",
    Base.metadata,
    Column("id_co_so", BigInteger, ForeignKey("co_so_san.id"), primary_key=True),
    Column("id_tien_ich", SmallInteger, ForeignKey("tien_ich.id"), primary_key=True),
    Column("ngay_tao", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)


class CoSoSan(Base):
    __tablename__ = "co_so_san"
    __table_args__ = (
        CheckConstraint("gio_mo < gio_dong", name="ck_co_so_gio_mo_dong"),
        CheckConstraint(
            "duong_dan_gpkd IS NOT NULL OR id_tep_tin_gpkd IS NOT NULL",
            name="ck_co_so_gpkd_co_tep",
        ),
        CheckConstraint(
            "trang_thai NOT IN ('TU_CHOI', 'BI_DINH_CHI') OR ly_do_tu_choi IS NOT NULL",
            name="ck_co_so_ly_do_tu_choi",
        ),
        CheckConstraint("vi_do BETWEEN -90 AND 90", name="ck_co_so_vi_do"),
        CheckConstraint("kinh_do BETWEEN -180 AND 180", name="ck_co_so_kinh_do"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_chu_san: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    id_nguoi_duyet: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"))
    id_tep_tin_gpkd: Mapped[int | None] = mapped_column(ForeignKey("tep_tin.id"))
    ten: Mapped[str] = mapped_column(String(150), nullable=False)
    dia_chi: Mapped[str] = mapped_column(String(300), nullable=False)
    quan_huyen: Mapped[str] = mapped_column(String(100), nullable=False)
    vi_do: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    kinh_do: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    so_dien_thoai: Mapped[str | None] = mapped_column(String(15))
    mo_ta: Mapped[str | None] = mapped_column(Text)
    gio_mo: Mapped[time] = mapped_column(Time, nullable=False, server_default=text("'05:00:00'"))
    gio_dong: Mapped[time] = mapped_column(Time, nullable=False, server_default=text("'22:00:00'"))
    duong_dan_gpkd: Mapped[str | None] = mapped_column(String(300))
    trang_thai: Mapped[TrangThaiCoSo] = mapped_column(
        Enum(TrangThaiCoSo, name="trang_thai_co_so_san"),
        nullable=False,
        server_default=TrangThaiCoSo.CHO_DUYET.value,
    )
    ly_do_tu_choi: Mapped[str | None] = mapped_column(String(500))
    ngay_duyet: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class TienIch(Base):
    __tablename__ = "tien_ich"

    id: Mapped[int] = mapped_column(SmallInteger, Identity(), primary_key=True)
    ten: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AnhCoSo(Base):
    __tablename__ = "anh_co_so"
    __table_args__ = (
        CheckConstraint(
            "duong_dan IS NOT NULL OR id_tep_tin IS NOT NULL",
            name="ck_anh_co_so_co_tep",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_co_so: Mapped[int] = mapped_column(ForeignKey("co_so_san.id"), nullable=False)
    id_tep_tin: Mapped[int | None] = mapped_column(ForeignKey("tep_tin.id"))
    duong_dan: Mapped[str | None] = mapped_column(String(300))
    thu_tu: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class SanCon(Base):
    __tablename__ = "san_con"
    __table_args__ = (UniqueConstraint("id_co_so", "ten", name="uq_san_con_co_so_ten"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_co_so: Mapped[int] = mapped_column(ForeignKey("co_so_san.id"), nullable=False)
    ten: Mapped[str] = mapped_column(String(50), nullable=False)
    loai_san: Mapped[LoaiSan] = mapped_column(
        Enum(LoaiSan, name="loai_san"), nullable=False, server_default=LoaiSan.TIEU_CHUAN.value
    )
    mo_ta: Mapped[str | None] = mapped_column(String(200))
    trang_thai: Mapped[TrangThaiSanCon] = mapped_column(
        Enum(TrangThaiSanCon, name="trang_thai_san_con"),
        nullable=False,
        server_default=TrangThaiSanCon.HOAT_DONG.value,
    )
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class BangGia(Base):
    __tablename__ = "bang_gia"
    __table_args__ = (
        CheckConstraint("gio_bat_dau < gio_ket_thuc", name="ck_bang_gia_khung_gio"),
        CheckConstraint(
            "gio_bat_dau >= TIME '05:00' AND gio_ket_thuc <= TIME '22:00'",
            name="ck_bang_gia_gio_mo_cua",
        ),
        CheckConstraint(
            "don_gia_co_ban > 0 AND don_gia_co_ban % 2000 = 0",
            name="ck_bang_gia_don_gia",
        ),
        CheckConstraint("he_so_gia > 0", name="ck_bang_gia_he_so"),
        CheckConstraint(
            "hieu_luc_den IS NULL OR hieu_luc_den > thoi_diem_hieu_luc",
            name="ck_bang_gia_hieu_luc",
        ),
        ExcludeConstraint(
            ("id_co_so", "="),
            ("loai_san", "="),
            ("loai_ngay", "="),
            (
                text(
                    "int4range("
                    "EXTRACT(EPOCH FROM gio_bat_dau)::integer / 60, "
                    "EXTRACT(EPOCH FROM gio_ket_thuc)::integer / 60, '[)')"
                ),
                "&&",
            ),
            (
                text("tstzrange(thoi_diem_hieu_luc, hieu_luc_den, '[)')"),
                "&&",
            ),
            using="gist",
            name="excl_bang_gia_khung_gio_hieu_luc",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_co_so: Mapped[int] = mapped_column(ForeignKey("co_so_san.id"), nullable=False)
    loai_san: Mapped[LoaiSan] = mapped_column(Enum(LoaiSan, name="loai_san"), nullable=False)
    loai_ngay: Mapped[LoaiNgay] = mapped_column(Enum(LoaiNgay, name="loai_ngay"), nullable=False)
    gio_bat_dau: Mapped[time] = mapped_column(Time, nullable=False)
    gio_ket_thuc: Mapped[time] = mapped_column(Time, nullable=False)
    don_gia_co_ban: Mapped[int] = mapped_column(nullable=False)
    he_so_gia: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), nullable=False, server_default=text("1.00")
    )
    thoi_diem_hieu_luc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    hieu_luc_den: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class NgayLe(Base):
    __tablename__ = "ngay_le"

    ngay: Mapped[date] = mapped_column(Date, primary_key=True)
    ten: Mapped[str] = mapped_column(String(100), nullable=False)
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
