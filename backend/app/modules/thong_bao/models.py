from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Identity, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.domain_enums import LoaiDoiTuongThongBao, LoaiThongBao


class ThongBao(Base):
    __tablename__ = "thong_bao"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_nguoi_nhan: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    loai: Mapped[LoaiThongBao] = mapped_column(
        Enum(LoaiThongBao, name="loai_thong_bao"), nullable=False
    )
    doi_tuong_loai: Mapped[LoaiDoiTuongThongBao | None] = mapped_column(
        Enum(LoaiDoiTuongThongBao, name="loai_doi_tuong_thong_bao")
    )
    id_doi_tuong: Mapped[int | None] = mapped_column(BigInteger)
    tieu_de: Mapped[str] = mapped_column(String(200), nullable=False)
    noi_dung: Mapped[str] = mapped_column(Text, nullable=False)
    thoi_diem_doc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
