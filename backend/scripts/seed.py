"""Nạp 14 trình độ và tài khoản Admin (BR-04). Chạy: python -m scripts.seed

--tao-bang: tạo bảng nguoi_dung, trinh_do (chỉ dùng tạm, trước khi có migration chung).
"""
import os
import sys

from dotenv import load_dotenv
from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import Base, get_engine
from app.core.security import hash_password
from app.modules.tai_khoan import validators as v
from app.modules.tai_khoan.models import NguoiDung, TrinhDo, VaiTro

TRINH_DO = {
    14: "Nhập Môn / Newbie", 13: "Yếu", 12: "Trung Bình Yếu", 11: "Trung Bình",
    10: "Trung Bình Khá", 9: "Khá", 8: "Khá +", 7: "VĐV Trẻ / Bán chuyên",
    6: "VĐV Tỉnh / Thành", 5: "VĐV Quốc Gia", 4: "BWF #151–300", 3: "BWF #51–150",
    2: "BWF #11–50", 1: "BWF #1–10",
}


def seed_trinh_do(db: Session) -> None:
    for ma, ten in TRINH_DO.items():
        db.merge(TrinhDo(ma=ma, ten=ten))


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
    load_dotenv()
    engine = get_engine()
    if "--tao-bang" in sys.argv:
        Base.metadata.create_all(engine)
    with Session(engine) as db:
        seed_trinh_do(db)
        db.flush()
        seed_admin(db)
        db.commit()
    print("Đã nạp dữ liệu nền.")


if __name__ == "__main__":
    main()
