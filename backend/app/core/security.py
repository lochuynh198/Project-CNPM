"""Băm mật khẩu (NFR08) và JWT HS256 (NFR07, BR-07)."""
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings

ALGORITHM = "HS256"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode()
    if len(raw) > 72:  # giới hạn của bcrypt
        return False
    return bcrypt.checkpw(raw, password_hash.encode())


def password_stamp(password_hash: str) -> str:
    """Dấu vết của mật khẩu hiện tại: đổi mật khẩu thì mọi token cũ hết hiệu lực."""
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, password_hash.encode(), hashlib.sha256).hexdigest()[:16]


def create_access_token(user_id: int, role: str, password_hash: str) -> str:
    settings = get_settings()
    now = now_utc()
    payload = {
        "sub": str(user_id),
        "role": role,
        "pv": password_stamp(password_hash),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        get_settings().jwt_secret,
        algorithms=[ALGORITHM],
        options={"require": ["sub", "role", "pv", "exp"]},
    )
