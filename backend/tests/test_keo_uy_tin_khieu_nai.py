"""Integration tests cho UC-12, UC-13, UC-14 (Keo), UC-15 (DanhGia/UyTin), UC-16 & UC-28 (KhieuNai)."""
from datetime import timedelta

from sqlalchemy import select

from app.core.domain_enums import (
    LoaiDatSan, LoaiKhieuNai, LoaiSan, TrangThaiCoSo, TrangThaiDatSan,
    TrangThaiKeo, TrangThaiKhieuNai, TrangThaiSanCon,
)
from app.core.security import hash_password, now_utc
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan, HoanTien
from app.modules.keo.models import Keo
from app.modules.tai_khoan.models import NguoiDung, VaiTro

PW = "MatKhau123"


def _make_user(db, *, name: str, email: str, phone: str, role: VaiTro, rep: int = 90) -> NguoiDung:
    u = NguoiDung(
        ten_hien_thi=name,
        email=email,
        so_dien_thoai=phone,
        mat_khau_hash=hash_password(PW),
        vai_tro=role,
        diem_uy_tin=rep,
    )
    db.add(u)
    db.flush()
    return u


def _auth(client, email: str) -> dict[str, str]:
    r = client.post("/api/auth/dang-nhap", json={"email": email, "mat_khau": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _make_booking(db, owner: NguoiDung, player: NguoiDung, *, offset_hours: int = 24) -> DatSan:
    co_so = CoSoSan(
        id_chu_san=owner.id,
        ten="San Cau Long Test",
        dia_chi="123 Duong ABC",
        quan_huyen="Quan 10",
        vi_do=10.77,
        kinh_do=106.66,
        duong_dan_gpkd="uploads/gpkd.pdf",
        trang_thai=TrangThaiCoSo.DANG_HOAT_DONG,
    )
    db.add(co_so)
    db.flush()
    san_con = SanCon(
        id_co_so=co_so.id,
        ten="San 1",
        loai_san=LoaiSan.TIEU_CHUAN,
        trang_thai=TrangThaiSanCon.HOAT_DONG,
    )
    db.add(san_con)
    db.flush()
    bat_dau = now_utc() + timedelta(hours=offset_hours)
    ds = DatSan(
        ma_dat_san=f"DS-TEST-{player.id}-{abs(offset_hours)}",
        id_nguoi_dat=player.id,
        id_san_con=san_con.id,
        loai_dat=LoaiDatSan.TRUC_TUYEN,
        bat_dau=bat_dau,
        ket_thuc=bat_dau + timedelta(hours=2),
        tong_tien=200000,
        tien_coc=100000,
        trang_thai=TrangThaiDatSan.DA_COC,
    )
    db.add(ds)
    db.commit()
    return ds


def test_keo_tao_tham_gia_rut_sat_gio(client, db):
    owner = _make_user(db, name="ChuSan1", email="owner1@gmail.com", phone="0901111111", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Player1", email="p1@gmail.com", phone="0902222222", role=VaiTro.NGUOI_CHOI, rep=90)
    p2 = _make_user(db, name="Player2", email="p2@gmail.com", phone="0903333333", role=VaiTro.NGUOI_CHOI, rep=80)
    p_low = _make_user(db, name="PlayerLow", email="plow@gmail.com", phone="0904444444", role=VaiTro.NGUOI_CHOI, rep=55)
    ds_sat = _make_booking(db, owner, p1, offset_hours=12)  # < 24h phải bị chặn
    ds = _make_booking(db, owner, p1, offset_hours=30)      # >= 24h hợp lệ

    h1 = _auth(client, p1.email)
    h2 = _auth(client, p2.email)
    h_low = _auth(client, p_low.email)

    # UC-12: Tạo kèo dưới 24 giờ trước giờ chơi bị chặn 400
    assert (
        client.post(
            "/api/keo",
            headers=h1,
            json={"id_dat_san": ds_sat.id, "ma_trinh_do": 8, "tong_so_nguoi": 2},
        ).status_code
        == 400
    )

    # UC-12: Tạo kèo thành công (2 người, >= 24 giờ trước giờ chơi)
    r = client.post(
        "/api/keo",
        headers=h1,
        json={"id_dat_san": ds.id, "ma_trinh_do": 8, "tong_so_nguoi": 2, "chi_phi_du_kien": 50000},
    )
    assert r.status_code == 201, r.text
    keo_id = r.json()["id"]
    assert r.json()["so_nguoi_hien_tai"] == 1

    # Uy tín < 60 bị chặn tham gia (BR-29)
    assert client.post(f"/api/keo/{keo_id}/tham-gia", headers=h_low).status_code == 403

    # UC-13: Player 2 tham gia -> kèo đủ người
    r_join = client.post(f"/api/keo/{keo_id}/tham-gia", headers=h2)
    assert r_join.status_code == 200
    assert r_join.json()["trang_thai"] == TrangThaiKeo.DA_DU_NGUOI.value

    # UC-14: Chủ kèo không được tự rút bằng luồng thành viên
    assert client.post(f"/api/keo/{keo_id}/rut", headers=h1).status_code == 400

    # Đẩy mốc bat_dau xuống còn 5 giờ để test rút sát giờ (< 8h)
    db_ds = db.get(DatSan, ds.id)
    db_ds.bat_dau = now_utc() + timedelta(hours=5)
    db_ds.ket_thuc = db_ds.bat_dau + timedelta(hours=2)
    db.commit()

    # UC-14: Player 2 rút sát giờ (< 8h) -> trừ 5 điểm uy tín, kèo mở lại DANG_TUYEN
    r_leave = client.post(f"/api/keo/{keo_id}/rut", headers=h2)
    assert r_leave.status_code == 200
    assert r_leave.json()["bi_tru_diem_uy_tin"] is True
    assert r_leave.json()["diem_uy_tin_moi"] == 75
    assert r_leave.json()["trang_thai_keo"] == TrangThaiKeo.DANG_TUYEN.value


def test_danh_gia_an_danh_va_uy_tin(client, db):
    owner = _make_user(db, name="ChuSan2", email="owner2@gmail.com", phone="0911111111", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="PlayerA", email="pa@gmail.com", phone="0912222222", role=VaiTro.NGUOI_CHOI, rep=90)
    p2 = _make_user(db, name="PlayerB", email="pb@gmail.com", phone="0913333333", role=VaiTro.NGUOI_CHOI, rep=90)
    ds = _make_booking(db, owner, p1, offset_hours=24)

    h1 = _auth(client, p1.email)
    h2 = _auth(client, p2.email)

    keo_id = client.post(
        "/api/keo",
        headers=h1,
        json={"id_dat_san": ds.id, "ma_trinh_do": 8, "tong_so_nguoi": 2},
    ).json()["id"]
    client.post(f"/api/keo/{keo_id}/tham-gia", headers=h2)

    # Giả lập trận vừa kết thúc 2 giờ trước
    db_ds = db.get(DatSan, ds.id)
    db_ds.bat_dau = now_utc() - timedelta(hours=4)
    db_ds.ket_thuc = now_utc() - timedelta(hours=2)
    db_keo = db.get(Keo, keo_id)
    db_keo.trang_thai = TrangThaiKeo.HOAN_THANH
    db.commit()

    # UC-15: Player A đánh giá tốt Player B -> +2 điểm uy tín và ẩn danh người đánh giá
    r_rate = client.post(
        f"/api/keo/{keo_id}/danh-gia",
        headers=h1,
        json={
            "id_nguoi_duoc_danh_gia": p2.id,
            "diem_dung_gio": 5,
            "diem_thai_do": 5,
            "diem_trinh_do": 4,
            "nhan_xet": "Choi rat tot",
        },
    )
    assert r_rate.status_code == 201, r_rate.text
    assert "id_nguoi_danh_gia" not in r_rate.json()

    # Đánh giá trùng bị chặn 409
    assert (
        client.post(
            f"/api/keo/{keo_id}/danh-gia",
            headers=h1,
            json={"id_nguoi_duoc_danh_gia": p2.id, "diem_dung_gio": 5, "diem_thai_do": 5, "diem_trinh_do": 5},
        ).status_code
        == 409
    )

    r_rep = client.get("/api/uy-tin/cua-toi", headers=h2)
    assert r_rep.status_code == 200
    assert r_rep.json()["diem_uy_tin"] == 92


def test_khieu_nai_va_admin_xu_ly(client, db):
    player = _make_user(db, name="NguoiGui1", email="gui1@gmail.com", phone="0921111111", role=VaiTro.NGUOI_CHOI, rep=80)
    admin = _make_user(db, name="AdminQA", email="adminqa@gmail.com", phone="0922222222", role=VaiTro.ADMIN, rep=90)
    db.commit()

    hp = _auth(client, player.email)
    ha = _auth(client, admin.email)

    # UC-16: Gửi khiếu nại không cần id_dat_san (BR-97)
    r_create = client.post(
        "/api/khieu-nai",
        headers=hp,
        json={
            "loai": LoaiKhieuNai.HOAN_COC.value,
            "so_tien": 120000,
            "ma_giao_dich_vnpay": "VNP-998877",
            "tieu_de": "Tru tien nhung chua tao don",
            "noi_dung": "Toi da thanh toan coc 120000 qua VNPay nhung he thong khong tao lich.",
        },
    )
    assert r_create.status_code == 201, r_create.text
    kn_id = r_create.json()["id"]
    assert r_create.json()["trang_thai"] == TrangThaiKhieuNai.CHO_TIEP_NHAN.value

    # UC-28: Admin tiếp nhận & chấp thuận hoàn tiền + phục hồi 5 điểm uy tín
    assert client.post(f"/api/admin/khieu-nai/{kn_id}/tiep-nhan", headers=ha).status_code == 200
    r_resolve = client.post(
        f"/api/admin/khieu-nai/{kn_id}/xu-ly",
        headers=ha,
        json={
            "chap_thuan": True,
            "phan_hoi": "Da doi chieu ma VNP-998877, chap nhan hoan 100% coc va phuc hoi diem.",
            "so_diem_phuc_hoi": 5,
            "tao_lenh_hoan_tien": True,
        },
    )
    assert r_resolve.status_code == 200, r_resolve.text
    assert r_resolve.json()["trang_thai"] == TrangThaiKhieuNai.DA_GIAI_QUYET.value

    # NFR02: Ticket đã đóng không cho xử lý lại (409)
    assert (
        client.post(
            f"/api/admin/khieu-nai/{kn_id}/xu-ly",
            headers=ha,
            json={"chap_thuan": False, "phan_hoi": "Thu sua lai bien ban da dong."},
        ).status_code
        == 409
    )

    # Kiểm tra đã tạo lệnh hoàn tiền & cộng 5 điểm uy tín
    ht = db.scalar(select(HoanTien).where(HoanTien.id_khieu_nai == kn_id))
    assert ht is not None and ht.so_tien == 120000
    assert client.get("/api/uy-tin/cua-toi", headers=hp).json()["diem_uy_tin"] == 85
