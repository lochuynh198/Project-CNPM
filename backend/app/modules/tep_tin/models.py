"""PostgreSQL-backed metadata and content for uploaded files."""
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Identity,
    Integer,
    LargeBinary,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TepTin(Base):
    __tablename__ = "tep_tin"
    __table_args__ = (
        CheckConstraint(
            "kich_thuoc > 0 AND octet_length(du_lieu) = kich_thuoc",
            name="ck_tep_tin_kich_thuoc",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    ten_tep: Mapped[str] = mapped_column(String(255), nullable=False)
    loai_mime: Mapped[str] = mapped_column(String(100), nullable=False)
    kich_thuoc: Mapped[int] = mapped_column(Integer, nullable=False)
    du_lieu: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    ngay_tao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
