"""Nạp danh mục nền và tài khoản Admin. Schema được quản lý bằng Alembic."""
import argparse
import os

from dotenv import load_dotenv
from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.database import get_engine
from app.core.security import hash_password
from app.modules.co_so.models import TienIch
from app.modules.tai_khoan import validators as v
from app.modules.tai_khoan.models import NguoiDung, TrinhDo, VaiTro

TRINH_DO = {
    14: "Nhập Môn / Newbie", 13: "Yếu", 12: "Trung Bình Yếu", 11: "Trung Bình",
    10: "Trung Bình Khá", 9: "Khá", 8: "Khá +", 7: "VĐV Trẻ / Bán chuyên",
    6: "VĐV Tỉnh / Thành", 5: "VĐV Quốc Gia", 4: "BWF #151–300", 3: "BWF #51–150",
    2: "BWF #11–50", 1: "BWF #1–10",
}

TIEN_ICH = (
    "Bãi đỗ xe",
    "Wifi",
    "Căng tin",
    "Máy lạnh",
    "Phòng thay đồ",
)


def seed_trinh_do(db: Session) -> None:
    for ma, ten in TRINH_DO.items():
        db.merge(TrinhDo(ma=ma, ten=ten))


def seed_tien_ich(db: Session) -> None:
    existing = set(db.scalars(select(TienIch.ten)))
    db.add_all(TienIch(ten=ten) for ten in TIEN_ICH if ten not in existing)


def seed_catalogs(db: Session) -> None:
    seed_trinh_do(db)
    seed_tien_ich(db)


def seed_admin(db: Session) -> None:
    email = os.getenv("ADMIN_EMAIL")
    if not email:
        print("Không có ADMIN_EMAIL, bỏ qua tạo Admin.")
        return
    email = v.check_gmail(TypeAdapter(EmailStr).validate_python(email))
    if db.scalar(select(NguoiDung).where(NguoiDung.email == email)):
        print("Admin đã tồn tại.")
        return
    db.add(NguoiDung(
        email=email,
        ten_hien_thi=v.check_display_name(os.getenv("ADMIN_NAME", "Admin")),
        so_dien_thoai=v.check_phone(os.getenv("ADMIN_PHONE")),
        mat_khau_hash=hash_password(v.check_password(os.getenv("ADMIN_PASSWORD", ""))),
        vai_tro=VaiTro.ADMIN,
    ))


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    load_dotenv()
    engine = get_engine()
    with Session(engine) as db:
        seed_catalogs(db)
        db.flush()
        seed_admin(db)
        db.commit()
    print("Đã nạp dữ liệu nền.")


if __name__ == "__main__":
    main()
