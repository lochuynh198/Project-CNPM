from datetime import datetime

from sqlalchemy import (
    BigInteger, CheckConstraint, DateTime, Enum, ForeignKey, Identity, Index,
    Integer, String, Text, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.domain_enums import LoaiKhieuNai, LoaiLichSuKhoaTaiKhoan, TrangThaiKhieuNai


class KhieuNai(Base):
    __tablename__ = "khieu_nai"
    __table_args__ = (
        CheckConstraint("so_tien >= 0", name="ck_khieu_nai_so_tien"),
        Index("ix_khieu_nai_nguoi_gui", "id_nguoi_gui"),
        Index("ix_khieu_nai_trang_thai", "trang_thai"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    ma_ticket: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    id_nguoi_gui: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    id_dat_san: Mapped[int | None] = mapped_column(ForeignKey("dat_san.id"))
    id_admin_xu_ly: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"))
    loai: Mapped[LoaiKhieuNai] = mapped_column(
        Enum(LoaiKhieuNai, name="loai_khieu_nai"), nullable=False
    )
    so_tien: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    ma_giao_dich_vnpay: Mapped[str | None] = mapped_column(String(40))
    tieu_de: Mapped[str] = mapped_column(String(200), nullable=False)
    noi_dung: Mapped[str] = mapped_column(Text, nullable=False)
    trang_thai: Mapped[TrangThaiKhieuNai] = mapped_column(
        Enum(TrangThaiKhieuNai, name="trang_thai_khieu_nai"), nullable=False
    )
    phan_hoi: Mapped[str | None] = mapped_column(Text)
    thoi_diem_xu_ly: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    han_khang_nghi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class AnhKhieuNai(Base):
    __tablename__ = "anh_khieu_nai"
    __table_args__ = (
        CheckConstraint(
            "duong_dan IS NOT NULL OR id_tep_tin IS NOT NULL",
            name="ck_anh_khieu_nai_co_tep",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_khieu_nai: Mapped[int] = mapped_column(ForeignKey("khieu_nai.id"), nullable=False)
    id_tep_tin: Mapped[int | None] = mapped_column(ForeignKey("tep_tin.id"))
    duong_dan: Mapped[str | None] = mapped_column(String(300))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class LichSuKhoaTaiKhoan(Base):
    __tablename__ = "lich_su_khoa_tai_khoan"
    __table_args__ = (
        CheckConstraint(
            "loai = 'TAM_KHOA' OR khoa_den IS NULL",
            name="ck_lich_su_khoa_khoa_den",
        ),
        Index("ix_lich_su_khoa_nguoi_dung", "id_nguoi_dung"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_nguoi_dung: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    id_admin: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    loai: Mapped[LoaiLichSuKhoaTaiKhoan] = mapped_column(
        Enum(LoaiLichSuKhoaTaiKhoan, name="loai_lich_su_khoa_tai_khoan"),
        nullable=False,
    )
    ly_do: Mapped[str] = mapped_column(String(500), nullable=False)
    khoa_den: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
