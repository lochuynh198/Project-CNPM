"""Ánh xạ bảng nguoi_dung và trinh_do theo Thiết kế dữ liệu (mục 4.2.1)."""
import enum
from datetime import datetime

from sqlalchemy import (
    CHAR, BigInteger, CheckConstraint, DateTime, Enum, ForeignKey, Identity, Index,
    SmallInteger, String, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class VaiTro(str, enum.Enum):
    NGUOI_CHOI = "NGUOI_CHOI"
    CHU_SAN = "CHU_SAN"
    ADMIN = "ADMIN"


class TrangThaiTaiKhoan(str, enum.Enum):
    HOAT_DONG = "HOAT_DONG"
    TAM_KHOA = "TAM_KHOA"
    KHOA_VINH_VIEN = "KHOA_VINH_VIEN"


class TrinhDo(Base):
    __tablename__ = "trinh_do"
    __table_args__ = (CheckConstraint("ma BETWEEN 1 AND 14", name="ck_trinh_do_ma"),)

    ma: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    ten: Mapped[str] = mapped_column(String(50))
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class NguoiDung(Base):
    __tablename__ = "nguoi_dung"
    __table_args__ = (
        CheckConstraint("email LIKE '%@gmail.com'", name="ck_nguoi_dung_email"),
        CheckConstraint("so_dien_thoai ~ '^[0-9]{10}$'", name="ck_nguoi_dung_sdt"),
        CheckConstraint("diem_uy_tin BETWEEN 0 AND 100", name="ck_nguoi_dung_uy_tin"),
        CheckConstraint("so_lan_dang_nhap_sai >= 0", name="ck_nguoi_dung_sai"),
        Index("ix_nguoi_dung_diem_uy_tin", "diem_uy_tin"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    ten_hien_thi: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    so_dien_thoai: Mapped[str] = mapped_column(CHAR(10), unique=True)
    mat_khau_hash: Mapped[str] = mapped_column(CHAR(60))
    vai_tro: Mapped[VaiTro] = mapped_column(Enum(VaiTro, name="vai_tro"))
    ma_trinh_do: Mapped[int | None] = mapped_column(ForeignKey("trinh_do.ma"))
    diem_uy_tin: Mapped[int] = mapped_column(SmallInteger, default=90, server_default=text("90"))
    trang_thai: Mapped[TrangThaiTaiKhoan] = mapped_column(
        Enum(TrangThaiTaiKhoan, name="trang_thai_tai_khoan"),
        default=TrangThaiTaiKhoan.HOAT_DONG,
        server_default=TrangThaiTaiKhoan.HOAT_DONG.value,
    )
    khoa_den: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_cap_nhat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    so_lan_dang_nhap_sai: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default=text("0")
    )
    khoa_dang_nhap_den: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def bi_khoa(self, now: datetime) -> bool:
        """BR-05: Admin khóa, hoặc người chơi có điểm uy tín về 0."""
        if self.vai_tro == VaiTro.NGUOI_CHOI and self.diem_uy_tin <= 0:
            return True
        if self.trang_thai == TrangThaiTaiKhoan.KHOA_VINH_VIEN:
            return True
        if self.trang_thai == TrangThaiTaiKhoan.TAM_KHOA:
            return self.khoa_den is None or self.khoa_den > now
        return False
