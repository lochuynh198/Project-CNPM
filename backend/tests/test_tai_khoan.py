from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import get_settings
from app.core.deps import require_roles
from app.core.errors import register_error_handlers
from app.core.security import now_utc
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, VaiTro
from app.modules.tai_khoan.repository import TaiKhoanRepository

PASSWORD = "MatKhau123"


def form(**kw):
    data = dict(ten_hien_thi="Khoa", email="khoa@gmail.com", so_dien_thoai="0901234567",
                vai_tro="NGUOI_CHOI", mat_khau=PASSWORD, xac_nhan_mat_khau=PASSWORD)
    return data | kw


def register(client, **kw):
    return client.post("/api/auth/dang-ky", json=form(**kw))


def login(client, password=PASSWORD, email="khoa@gmail.com"):
    return client.post("/api/auth/dang-nhap", json={"email": email, "mat_khau": password})


def auth(client, **kw):
    r = login(client, **kw)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def get_user(db):
    db.expire_all()
    return db.scalar(select(NguoiDung))


# --- UC-01 ---
def test_dang_ky_thanh_cong(client, db):
    assert register(client, email=" Khoa@Gmail.com ").status_code == 201
    user = get_user(db)
    assert user.email == "khoa@gmail.com"
    assert user.diem_uy_tin == 90
    assert user.mat_khau_hash != PASSWORD and len(user.mat_khau_hash) == 60


@pytest.mark.parametrize("field,value", [
    ("mat_khau", "matkhau123"), ("mat_khau", "MATKHAU123"), ("mat_khau", "MatKhauABC"),
    ("mat_khau", "Ab1"), ("mat_khau", "Aa1" + "x" * 30), ("mat_khau", "Aa1" + "ậ" * 29),
    ("so_dien_thoai", "090123456"), ("so_dien_thoai", "0012345678"), ("so_dien_thoai", "1901234567"), ("so_dien_thoai", "09012abc67"),
    ("email", "khoa@badminton.vn"), ("email", "khong-phai-email"),
    ("ten_hien_thi", "   "), ("ten_hien_thi", "a" * 51), ("vai_tro", "ADMIN"),
    ("so_dien_thoai", "0201234567"), ("ten_hien_thi", "Lê Nguyễn Anh Khoa"),  # mới thêm
])
def test_dang_ky_du_lieu_sai(client, field, value):
    data = form(**{field: value})
    if field == "mat_khau":
        data["xac_nhan_mat_khau"] = value
    r = client.post("/api/auth/dang-ky", json=data)
    assert r.status_code == 422
    assert field in r.json()["errors"]
    assert PASSWORD not in r.text


def test_dang_ky_xac_nhan_khong_khop(client):
    r = register(client, xac_nhan_mat_khau="Khac12345")
    assert r.json()["message"] == "Mật khẩu xác nhận không khớp"


def test_khong_tu_gan_diem_uy_tin(client):
    assert register(client, diem_uy_tin=100).status_code == 422


def test_dang_ky_trung(client):
    register(client)
    r = register(client)
    assert r.status_code == 409
    assert set(r.json()["errors"]) == {"ten_hien_thi", "email", "so_dien_thoai"}


def test_ten_hien_thi_phan_biet_hoa_thuong(client):
    register(client)
    r = register(client, ten_hien_thi="khoa", email="b@gmail.com", so_dien_thoai="0911111111")
    assert r.status_code == 201


@pytest.mark.parametrize("prefix", ["03", "05", "07", "08", "09"])
def test_cac_dau_so_hop_le(client, prefix):
    assert register(client, so_dien_thoai=prefix + "12345678").status_code == 201


# --- UC-02 ---
def test_dang_nhap_cap_jwt_30_phut(client):
    register(client)
    body = login(client).json()
    payload = jwt.decode(body["access_token"], get_settings().jwt_secret, algorithms=["HS256"])
    assert payload["role"] == body["vai_tro"] == "NGUOI_CHOI"
    assert payload["exp"] - payload["iat"] == 1800


def test_email_la_va_sai_mat_khau_cung_thong_bao(client):
    register(client)
    a, b = login(client, "Sai12345"), login(client, email="la@gmail.com")
    assert a.status_code == b.status_code == 401
    assert a.json()["message"] == b.json()["message"]


def test_khoa_sau_5_lan_sai(client, db):
    register(client)
    attempts = [login(client, "Sai12345") for _ in range(5)]
    assert [r.status_code for r in attempts] == [401] * 4 + [423]
    blocked = login(client)  # đúng mật khẩu vẫn bị chặn
    assert blocked.status_code == 423
    user = get_user(db)
    for r in (attempts[-1], blocked):  # FE cần thời điểm mở khóa để đếm ngược
        mo_khoa = datetime.fromisoformat(r.json()["errors"]["khoa_dang_nhap_den"])
        assert mo_khoa == user.khoa_dang_nhap_den
    assert timedelta(minutes=14) < user.khoa_dang_nhap_den - now_utc() <= timedelta(minutes=15)
    user.khoa_dang_nhap_den = now_utc() - timedelta(seconds=1)
    db.commit()
    assert login(client, "Sai12345").status_code == 401  # đếm lại từ đầu
    assert get_user(db).so_lan_dang_nhap_sai == 1


def test_dang_nhap_dung_reset_bo_dem(client, db):
    register(client)
    for _ in range(4):
        login(client, "Sai12345")
    assert login(client).status_code == 200
    assert get_user(db).so_lan_dang_nhap_sai == 0


def test_sai_dong_thoi_van_dem_du(client, db):
    register(client)
    with ThreadPoolExecutor(5) as pool:
        codes = sorted(pool.map(lambda _: login(client, "Sai12345").status_code, range(5)))
    assert codes == [401] * 4 + [423]
    assert get_user(db).so_lan_dang_nhap_sai == 5


@pytest.mark.parametrize("changes", [
    {"trang_thai": TrangThaiTaiKhoan.KHOA_VINH_VIEN},
    {"trang_thai": TrangThaiTaiKhoan.TAM_KHOA},
    {"diem_uy_tin": 0},
])
def test_tai_khoan_bi_khoa(client, db, changes):
    register(client)
    headers = auth(client)
    user = get_user(db)
    for k, val in changes.items():
        setattr(user, k, val)
    db.commit()
    assert login(client).status_code == 403
    assert client.get("/api/ho-so", headers=headers).status_code == 403  # phiên cũ cũng bị chặn


def test_het_han_tam_khoa(client, db):
    register(client)
    user = get_user(db)
    user.trang_thai, user.khoa_den = TrangThaiTaiKhoan.TAM_KHOA, now_utc() - timedelta(hours=1)
    db.commit()
    assert login(client).status_code == 200
    assert get_user(db).trang_thai == TrangThaiTaiKhoan.HOAT_DONG


def test_loi_ky_jwt(client, monkeypatch):
    register(client)
    monkeypatch.setattr("app.core.security.jwt.encode", lambda *a, **k: 1 / 0)
    r = login(client)
    assert r.status_code == 503 and r.json()["code"] == "LOI_XAC_THUC"


# --- JWT & phân quyền ---
def test_token_thieu_sai_het_han(client):
    register(client)
    settings = get_settings()
    token = auth(client)["Authorization"].split()[1]
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    expired = jwt.encode(payload | {"exp": now_utc() - timedelta(seconds=1)},
                         settings.jwt_secret, algorithm="HS256")
    forged = jwt.encode(payload, "x" * 40, algorithm="HS256")
    assert client.get("/api/ho-so").status_code == 401
    for bad in (expired, forged, "rac"):
        r = client.get("/api/ho-so", headers={"Authorization": f"Bearer {bad}"})
        assert r.status_code == 401


def test_phan_quyen_theo_vai_tro(client):
    register(client)
    probe = FastAPI()
    register_error_handlers(probe)

    @probe.get("/chu-san", dependencies=[Depends(require_roles(VaiTro.CHU_SAN))])
    def chu_san():
        return {}

    assert TestClient(probe).get("/chu-san", headers=auth(client)).status_code == 403
    register(client, ten_hien_thi="Chu", email="chu@gmail.com", so_dien_thoai="0911111111",
             vai_tro="CHU_SAN")
    headers = auth(client, email="chu@gmail.com")
    assert TestClient(probe).get("/chu-san", headers=headers).status_code == 200


# --- UC-03 ---
def test_xem_va_sua_ho_so(client):
    register(client)
    headers = auth(client)
    r = client.patch("/api/ho-so", headers=headers,
                     json={"so_dien_thoai": "0987654321", "ma_trinh_do": 11})
    assert r.status_code == 200, r.text
    body = client.get("/api/ho-so", headers=headers).json()
    assert body["so_dien_thoai"] == "0987654321"
    assert body["trinh_do"] == {"ma": 11, "ten": "Trung Bình"}
    assert body["diem_uy_tin"] == 90


@pytest.mark.parametrize("data", [
    {}, {"so_dien_thoai": ""}, {"so_dien_thoai": None}, {"ma_trinh_do": 15},
    {"diem_uy_tin": 100}, {"vai_tro": "ADMIN"},
])
def test_sua_ho_so_sai(client, data):
    register(client)
    assert client.patch("/api/ho-so", headers=auth(client), json=data).status_code == 422


def test_sua_trung_sdt(client):
    register(client)
    register(client, ten_hien_thi="B", email="b@gmail.com", so_dien_thoai="0911111111")
    r = client.patch("/api/ho-so", headers=auth(client), json={"so_dien_thoai": "0911111111"})
    assert r.status_code == 409
    assert "so_dien_thoai" in r.json()["errors"]


def test_hai_nguoi_cung_doi_sang_mot_sdt(client, monkeypatch):
    register(client)
    register(client, ten_hien_thi="B", email="b@gmail.com", so_dien_thoai="0911111111")
    headers = [auth(client), auth(client, email="b@gmail.com")]

    # Cả hai request phải kiểm tra trùng xong rồi mới được commit
    barrier = Barrier(2, timeout=10)
    kiem_tra_that = TaiKhoanRepository.truong_bi_trung

    def kiem_tra_roi_cho(self, **kw):
        ket_qua = kiem_tra_that(self, **kw)
        barrier.wait()
        return ket_qua

    monkeypatch.setattr(TaiKhoanRepository, "truong_bi_trung", kiem_tra_roi_cho)

    def doi_sdt(h):
        return client.patch("/api/ho-so", headers=h, json={"so_dien_thoai": "0987654321"})

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(doi_sdt, headers))

    assert sorted(r.status_code for r in results) == [200, 409]
    loser = next(r for r in results if r.status_code == 409)
    assert "so_dien_thoai" in loser.json()["errors"]


def test_chu_san_khong_co_uy_tin_va_trinh_do(client):
    register(client, vai_tro="CHU_SAN")
    headers = auth(client)
    assert client.get("/api/ho-so", headers=headers).json()["diem_uy_tin"] is None
    assert client.patch("/api/ho-so", headers=headers, json={"ma_trinh_do": 11}).status_code == 422


def change(client, headers, current, new, confirm=None):
    return client.post("/api/ho-so/doi-mat-khau", headers=headers, json={
        "mat_khau_hien_tai": current, "mat_khau_moi": new,
        "xac_nhan_mat_khau_moi": confirm or new})


def test_doi_mat_khau(client):
    register(client)
    old = auth(client)
    assert change(client, old, "Sai12345", "MoiHon123").status_code == 400
    assert change(client, old, PASSWORD, PASSWORD).status_code == 400
    assert change(client, old, PASSWORD, "yeu").status_code == 422
    assert change(client, old, PASSWORD, "MoiHon123", "Khac12345").status_code == 422
    r = change(client, old, PASSWORD, "MoiHon123")
    assert r.status_code == 200, r.text
    new = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/api/ho-so", headers=old).status_code == 401
    assert client.get("/api/ho-so", headers=new).status_code == 200
    assert login(client).status_code == 401
    assert login(client, "MoiHon123").status_code == 200


def test_danh_muc_trinh_do(client):
    assert len(client.get("/api/trinh-do").json()) == 14

@pytest.mark.parametrize("ten", ["Khoá", "Khoa 123"])
def test_ten_hien_thi_co_dau_hoac_khoang_trang(client, ten):
    r = register(client, ten_hien_thi=ten)
    assert r.status_code == 422
    assert "ten_hien_thi" in r.json()["errors"]