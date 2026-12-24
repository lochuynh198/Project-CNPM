from datetime import datetime

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Identity,
    Index, Integer, SmallInteger, String, Text, UniqueConstraint, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.domain_enums import (
    DiemDanh, TacNhanHuyKeo, TrangThaiKeo, TrangThaiThanhVienKeo,
)


class Keo(Base):
    __tablename__ = "keo"
    __table_args__ = (
        CheckConstraint("tong_so_nguoi >= 2", name="ck_keo_tong_so_nguoi"),
        CheckConstraint(
            "chi_phi_du_kien IS NULL OR chi_phi_du_kien >= 0",
            name="ck_keo_chi_phi_du_kien",
        ),
        Index("ix_keo_trang_thai", "trang_thai"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_dat_san: Mapped[int] = mapped_column(
        ForeignKey("dat_san.id"), nullable=False, unique=True
    )
    id_nguoi_tao: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    ma_trinh_do: Mapped[int] = mapped_column(ForeignKey("trinh_do.ma"), nullable=False)
    tom_tat: Mapped[str | None] = mapped_column(String(200))
    luu_y_tham_gia: Mapped[str | None] = mapped_column(Text)
    tong_so_nguoi: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    chi_phi_du_kien: Mapped[int | None] = mapped_column(Integer)
    trang_thai: Mapped[TrangThaiKeo] = mapped_column(
        Enum(TrangThaiKeo, name="trang_thai_keo"), nullable=False
    )
    huy_boi: Mapped[TacNhanHuyKeo | None] = mapped_column(
        Enum(TacNhanHuyKeo, name="tac_nhan_huy_keo")
    )
    thoi_diem_huy: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    da_gui_xac_nhan: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class ThanhVienKeo(Base):
    __tablename__ = "thanh_vien_keo"
    __table_args__ = (
        Index("ix_thanh_vien_keo_nguoi_choi", "id_nguoi_choi"),
    )

    id_keo: Mapped[int] = mapped_column(ForeignKey("keo.id"), primary_key=True)
    id_nguoi_choi: Mapped[int] = mapped_column(
        ForeignKey("nguoi_dung.id"), primary_key=True
    )
    trang_thai: Mapped[TrangThaiThanhVienKeo] = mapped_column(
        Enum(TrangThaiThanhVienKeo, name="trang_thai_thanh_vien_keo"),
        nullable=False,
        server_default=TrangThaiThanhVienKeo.THAM_GIA.value,
    )
    xac_nhan_tiep_tuc: Mapped[bool | None] = mapped_column(Boolean)
    diem_danh: Mapped[DiemDanh | None] = mapped_column(Enum(DiemDanh, name="diem_danh"))
    thoi_diem_diem_danh: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    thoi_diem_tham_gia: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    thoi_diem_rut: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class DanhGia(Base):
    __tablename__ = "danh_gia"
    __table_args__ = (
        CheckConstraint(
            "id_nguoi_danh_gia <> id_nguoi_duoc_danh_gia",
            name="ck_danh_gia_khong_tu_danh_gia",
        ),
        CheckConstraint("diem_dung_gio BETWEEN 1 AND 5", name="ck_danh_gia_dung_gio"),
        CheckConstraint("diem_thai_do BETWEEN 1 AND 5", name="ck_danh_gia_thai_do"),
        CheckConstraint("diem_trinh_do BETWEEN 1 AND 5", name="ck_danh_gia_trinh_do"),
        UniqueConstraint(
            "id_keo",
            "id_nguoi_danh_gia",
            "id_nguoi_duoc_danh_gia",
            name="uq_danh_gia_keo_nguoi_danh_gia",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_keo: Mapped[int] = mapped_column(ForeignKey("keo.id"), nullable=False)
    id_nguoi_danh_gia: Mapped[int] = mapped_column(
        ForeignKey("nguoi_dung.id"), nullable=False
    )
    id_nguoi_duoc_danh_gia: Mapped[int] = mapped_column(
        ForeignKey("nguoi_dung.id"), nullable=False
    )
    diem_dung_gio: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    diem_thai_do: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    diem_trinh_do: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    nhan_xet: Mapped[str | None] = mapped_column(String(500))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
