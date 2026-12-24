"""Quy tắc kiểm tra đầu vào dùng chung (BR-02, BR-03)."""
import re

PHONE_PATTERN = re.compile(r"0[35789][0-9]{8}")
NAME_PATTERN = re.compile(r"[A-Za-z0-9]{1,50}")
PASSWORD_RULE = "Mật khẩu phải từ 8 đến 32 ký tự, gồm chữ hoa, chữ thường và số"


def check_password(value: str) -> str:
    ok = (
        8 <= len(value) <= 32
        and len(value.encode()) <= 72
        and any(c.isupper() for c in value)
        and any(c.islower() for c in value)
        and any(c.isdigit() for c in value)
    )
    if not ok:
        raise ValueError(PASSWORD_RULE)
    return value


def check_phone(value: str | None) -> str:
    value = (value or "").strip()
    if not PHONE_PATTERN.fullmatch(value):
        raise ValueError("Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 03, 05, 07, 08, 09")
    return value


def check_display_name(value: str) -> str:
    value = value.strip()
    if not NAME_PATTERN.fullmatch(value):
        raise ValueError("Tên hiển thị gồm: Chữ không dấu và số, không có khoảng trắng.")
    return value


def check_gmail(value: str) -> str:
    value = value.strip().lower()
    if not value.endswith("@gmail.com"):
        raise ValueError("Email phải có đuôi @gmail.com")
    return value
