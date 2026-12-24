from datetime import datetime

from sqlalchemy import (
    BigInteger, CheckConstraint, DateTime, Enum, ForeignKey, Identity, Index,
    SmallInteger, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.domain_enums import LyDoUyTin


class LichSuUyTin(Base):
    __tablename__ = "lich_su_uy_tin"
    __table_args__ = (
        CheckConstraint("thay_doi <> 0", name="ck_lich_su_uy_tin_thay_doi"),
        CheckConstraint("diem_sau BETWEEN 0 AND 100", name="ck_lich_su_uy_tin_diem_sau"),
        CheckConstraint(
            "num_nonnulls(id_dat_san, id_keo, id_khieu_nai) = 1",
            name="ck_lich_su_uy_tin_mot_nguon",
        ),
        Index(
            "uq_lich_su_uy_tin_nguoi_ly_do_id_dat_san",
            "id_nguoi_dung",
            "ly_do",
            "id_dat_san",
            unique=True,
            postgresql_where=text("id_dat_san IS NOT NULL"),
        ),
        Index(
            "uq_lich_su_uy_tin_nguoi_ly_do_id_keo",
            "id_nguoi_dung",
            "ly_do",
            "id_keo",
            unique=True,
            postgresql_where=text("id_keo IS NOT NULL"),
        ),
        Index(
            "uq_lich_su_uy_tin_nguoi_ly_do_id_khieu_nai",
            "id_nguoi_dung",
            "ly_do",
            "id_khieu_nai",
            unique=True,
            postgresql_where=text("id_khieu_nai IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_nguoi_dung: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=False)
    thay_doi: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    diem_sau: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    ly_do: Mapped[LyDoUyTin] = mapped_column(
        Enum(LyDoUyTin, name="ly_do_uy_tin"), nullable=False
    )
    id_dat_san: Mapped[int | None] = mapped_column(ForeignKey("dat_san.id"))
    id_keo: Mapped[int | None] = mapped_column(ForeignKey("keo.id"))
    id_khieu_nai: Mapped[int | None] = mapped_column(ForeignKey("khieu_nai.id"))
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
