"""Integration tests cho UC-12, UC-13, UC-14 (Keo), UC-15 (DanhGia/UyTin), UC-16 & UC-28 (KhieuNai)."""
from datetime import date, time, timedelta

from sqlalchemy import select

from app.core.domain_enums import (
    LoaiDatSan, LoaiGiaoDich, LoaiKhieuNai, LoaiSan, PhuongThucThanhToan,
    TrangThaiCoSo, TrangThaiDatSan, TrangThaiGiaoDich, TrangThaiKeo,
    TrangThaiKhieuNai, TrangThaiSanCon,
)
from app.core.security import hash_password, now_utc
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan, GiaoDich, HoanTien, KhungGioDat
from app.modules.keo.models import Keo
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, VaiTro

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

    # Item 8: Vào lại rồi rút sát giờ lần 2 -> không trừ thêm và bi_tru_diem_uy_tin = False
    assert client.post(f"/api/keo/{keo_id}/tham-gia", headers=h2).status_code == 200
    r_leave2 = client.post(f"/api/keo/{keo_id}/rut", headers=h2)
    assert r_leave2.status_code == 200
    assert r_leave2.json()["bi_tru_diem_uy_tin"] is False
    assert r_leave2.json()["diem_uy_tin_moi"] == 75

    # Item 3: Sau khi trận đã bắt đầu thì không thể tham gia hoặc rút
    db_ds.bat_dau = now_utc() - timedelta(minutes=10)
    db.commit()
    assert client.post(f"/api/keo/{keo_id}/tham-gia", headers=h2).status_code == 400


def test_xac_nhan_tiep_tuc_br36_va_hoan_coc(client, db):
    owner = _make_user(db, name="ChuSan3", email="owner3@gmail.com", phone="0931111111", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Host3", email="host3@gmail.com", phone="0932222222", role=VaiTro.NGUOI_CHOI, rep=90)
    p2 = _make_user(db, name="Mem3", email="mem3@gmail.com", phone="0933333333", role=VaiTro.NGUOI_CHOI, rep=90)
    ds = _make_booking(db, owner, p1, offset_hours=30)
    db.add(KhungGioDat(id_dat_san=ds.id, id_san_con=ds.id_san_con, ngay=date.today(), gio_bat_dau=time(18, 0), don_gia=100000, dang_giu=True))
    gd = GiaoDich(
        id_dat_san=ds.id,
        loai=LoaiGiaoDich.COC,
        phuong_thuc=PhuongThucThanhToan.VNPAY,
        so_tien=100000,
        trang_thai=TrangThaiGiaoDich.THANH_CONG,
        thoi_diem_thanh_toan=now_utc(),
    )
    db.add(gd)
    db.commit()

    h1 = _auth(client, p1.email)
    h2 = _auth(client, p2.email)
    keo_id = client.post(
        "/api/keo",
        headers=h1,
        json={"id_dat_san": ds.id, "ma_trinh_do": 8, "tong_so_nguoi": 4},
    ).json()["id"]
    assert client.post(f"/api/keo/{keo_id}/tham-gia", headers=h2).status_code == 200

    # Ngoài khung 2–3 giờ (còn 30h) -> bị chặn 400
    assert client.post(f"/api/keo/{keo_id}/xac-nhan-tiep-tuc", headers=h2, json={"tiep_tuc": False}).status_code == 400

    # Đưa về đúng khung 2.5 giờ trước trận khi kèo vẫn thiếu người (2/4) -> hủy kèo + hủy đơn + trả slot + tạo HoanTien
    db_ds = db.get(DatSan, ds.id)
    db_ds.bat_dau = now_utc() + timedelta(hours=2, minutes=30)
    db_ds.ket_thuc = db_ds.bat_dau + timedelta(hours=2)
    db.commit()

    r_cancel = client.post(f"/api/keo/{keo_id}/xac-nhan-tiep-tuc", headers=h2, json={"tiep_tuc": False})
    assert r_cancel.status_code == 200, r_cancel.text
    assert r_cancel.json()["trang_thai"] == TrangThaiKeo.DA_HUY.value
    db.expire_all()
    assert db.get(DatSan, ds.id).trang_thai == TrangThaiDatSan.DA_HUY
    slot = db.scalar(select(KhungGioDat).where(KhungGioDat.id_dat_san == ds.id))
    assert slot.dang_giu is False
    ht = db.scalar(select(HoanTien).where(HoanTien.id_giao_dich == gd.id))
    assert ht is not None and ht.so_tien == 100000


def test_danh_gia_an_danh_va_uy_tin(client, db):
    owner = _make_user(db, name="ChuSan2", email="owner2@gmail.com", phone="0911111111", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="PlayerA", email="pa@gmail.com", phone="0912222222", role=VaiTro.NGUOI_CHOI, rep=90)
    p2 = _make_user(db, name="PlayerB", email="pb@gmail.com", phone="0913333333", role=VaiTro.NGUOI_CHOI, rep=90)
    p3 = _make_user(db, name="PlayerC", email="pc@gmail.com", phone="0914444444", role=VaiTro.NGUOI_CHOI, rep=90)
    p4 = _make_user(db, name="PlayerD", email="pd@gmail.com", phone="0915555555", role=VaiTro.NGUOI_CHOI, rep=90)
    ds = _make_booking(db, owner, p1, offset_hours=25)

    h1, h2, h3, h4 = _auth(client, p1.email), _auth(client, p2.email), _auth(client, p3.email), _auth(client, p4.email)

    keo_id = client.post(
        "/api/keo",
        headers=h1,
        json={"id_dat_san": ds.id, "ma_trinh_do": 8, "tong_so_nguoi": 4},
    ).json()["id"]
    for h in (h2, h3, h4):
        assert client.post(f"/api/keo/{keo_id}/tham-gia", headers=h).status_code == 200

    # Giả lập trận vừa kết thúc 2 giờ trước
    db_ds = db.get(DatSan, ds.id)
    db_ds.bat_dau = now_utc() - timedelta(hours=4)
    db_ds.ket_thuc = now_utc() - timedelta(hours=2)
    db_keo = db.get(Keo, keo_id)
    db_keo.trang_thai = TrangThaiKeo.HOAN_THANH
    db.commit()

    # Item 5: Player B nhận 1 sao, rồi 5 sao, rồi 5 sao -> TB trận = 3.67 >= 3.0 -> kết quả cuối +2 (92)
    r_low = client.post(
        f"/api/keo/{keo_id}/danh-gia",
        headers=h1,
        json={"id_nguoi_duoc_danh_gia": p2.id, "diem_dung_gio": 1, "diem_thai_do": 1, "diem_trinh_do": 1},
    )
    assert r_low.status_code == 201 and "id_nguoi_danh_gia" not in r_low.json()
    assert client.get("/api/uy-tin/cua-toi", headers=h2).json()["diem_uy_tin"] == 88

    assert client.post(
        f"/api/keo/{keo_id}/danh-gia",
        headers=h3,
        json={"id_nguoi_duoc_danh_gia": p2.id, "diem_dung_gio": 5, "diem_thai_do": 5, "diem_trinh_do": 5},
    ).status_code == 201
    assert client.post(
        f"/api/keo/{keo_id}/danh-gia",
        headers=h4,
        json={"id_nguoi_duoc_danh_gia": p2.id, "diem_dung_gio": 5, "diem_thai_do": 5, "diem_trinh_do": 5},
    ).status_code == 201

    # Đánh giá trùng bị chặn 409
    assert (
        client.post(
            f"/api/keo/{keo_id}/danh-gia",
            headers=h1,
            json={"id_nguoi_duoc_danh_gia": p2.id, "diem_dung_gio": 5, "diem_thai_do": 5, "diem_trinh_do": 5},
        ).status_code
        == 409
    )

    assert client.get("/api/uy-tin/cua-toi", headers=h2).json()["diem_uy_tin"] == 92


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

    # Item 10: Đường dẫn ảnh > 300 ký tự trả 422
    assert (
        client.post(
            "/api/khieu-nai",
            headers=hp,
            json={
                "loai": LoaiKhieuNai.HOAN_COC.value,
                "so_tien": 120000,
                "tieu_de": "Anh qua dai",
                "noi_dung": "Noi dung khieu nai hop le co do dai tren 20 ky tu.",
                "anh_bang_chung": ["x" * 301],
            },
        ).status_code
        == 422
    )

    # UC-28: Admin tiếp nhận; Item 12: hoàn vượt số tiền khiếu nại bị chặn 422
    assert client.post(f"/api/admin/khieu-nai/{kn_id}/tiep-nhan", headers=ha).status_code == 200
    assert (
        client.post(
            f"/api/admin/khieu-nai/{kn_id}/xu-ly",
            headers=ha,
            json={
                "chap_thuan": True,
                "phan_hoi": "Thu hoan so tien vuot muc khieu nai.",
                "tao_lenh_hoan_tien": True,
                "so_tien_hoan": 999000000,
            },
        ).status_code
        == 422
    )

    # Item 7: Giả lập tài khoản đang bị khóa vĩnh viễn do điểm về 0 -> phục hồi điểm mở lại HOAT_DONG
    db_player = db.get(NguoiDung, player.id)
    db_player.diem_uy_tin = 0
    db_player.trang_thai = TrangThaiTaiKhoan.KHOA_VINH_VIEN
    db.commit()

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

    # Kiểm tra đã tạo lệnh hoàn tiền, cộng 5 điểm uy tín và mở khóa lại tài khoản
    ht = db.scalar(select(HoanTien).where(HoanTien.id_khieu_nai == kn_id))
    assert ht is not None and ht.so_tien == 120000
    db.expire_all()
    assert db.get(NguoiDung, player.id).trang_thai == TrangThaiTaiKhoan.HOAT_DONG
    assert client.get("/api/uy-tin/cua-toi", headers=hp).json()["diem_uy_tin"] == 5

    # Danh sách Kanban Admin có trả tên người gửi
    kanban = client.get("/api/admin/khieu-nai", headers=ha).json()
    assert any(item["id"] == kn_id and item["ten_nguoi_gui"] == "NguoiGui1" for item in kanban)


def test_keo_bo_sung_ui_huy_keo_loc_thong_bao(client, db):
    from app.modules.thong_bao.models import ThongBao

    owner = _make_user(db, name="ChuSan4", email="owner4@gmail.com", phone="0941111111", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Host4", email="host4@gmail.com", phone="0942222222", role=VaiTro.NGUOI_CHOI, rep=90)
    p2 = _make_user(db, name="Mem4", email="mem4@gmail.com", phone="0943333333", role=VaiTro.NGUOI_CHOI, rep=85)
    ds = _make_booking(db, owner, p1, offset_hours=30)

    h1 = _auth(client, p1.email)
    h2 = _auth(client, p2.email)

    r_create = client.post(
        "/api/keo",
        headers=h1,
        json={"id_dat_san": ds.id, "ma_trinh_do": 8, "tong_so_nguoi": 4, "chi_phi_du_kien": 50000},
    )
    assert r_create.status_code == 201
    keo_data = r_create.json()
    keo_id = keo_data["id"]
    # Trả đầy đủ tên sân, địa chỉ, giờ chơi, tên & điểm uy tín người chơi
    assert keo_data["ten_co_so"] == "San Cau Long Test"
    assert keo_data["quan_huyen"] == "Quan 10"
    assert keo_data["ten_nguoi_tao"] == "Host4"
    assert keo_data["thanh_vien"][0]["ten_hien_thi"] == "Host4"

    # Lọc nâng cao theo quận & chi phí tối đa
    filtered = client.get("/api/keo", params={"quan_huyen": "Quan 10", "chi_phi_toi_da": 60000}).json()
    assert any(k["id"] == keo_id for k in filtered)
    assert client.get("/api/keo", params={"chi_phi_toi_da": 30000}).json() == []

    # Tham gia kèo -> gửi thông báo cho chủ kèo & xác nhận cho người tham gia (UC-13), hiện trong /api/keo/cua-toi
    assert client.post(f"/api/keo/{keo_id}/tham-gia", headers=h2).status_code == 200
    my_matches = client.get("/api/keo/cua-toi", headers=h2).json()
    assert any(k["id"] == keo_id for k in my_matches)
    tb_host = db.scalars(select(ThongBao).where(ThongBao.id_nguoi_nhan == p1.id)).all()
    assert len(tb_host) >= 1
    tb_mem_join = db.scalars(select(ThongBao).where(ThongBao.id_nguoi_nhan == p2.id)).all()
    assert len(tb_mem_join) >= 1

    # Mục 6: Số quá lớn trả 422 thay vì 503
    assert client.get("/api/keo", params={"chi_phi_toi_da": 1000000000000}).status_code == 422
    assert client.get("/api/keo/999999999999999999999999").status_code == 422

    # Gắn slot + giao dịch cọc cho ds để test hủy kèo >= 8h hoàn cọc và hủy đơn
    db.add(KhungGioDat(id_dat_san=ds.id, id_san_con=ds.id_san_con, ngay=date.today(), gio_bat_dau=time(18, 0), don_gia=100000, dang_giu=True))
    gd = GiaoDich(
        id_dat_san=ds.id,
        loai=LoaiGiaoDich.COC,
        phuong_thuc=PhuongThucThanhToan.VNPAY,
        so_tien=100000,
        trang_thai=TrangThaiGiaoDich.THANH_CONG,
        thoi_diem_thanh_toan=now_utc(),
    )
    db.add(gd)
    db.commit()

    # Chủ kèo hủy kèo >= 8h (UC-12, 8a) -> hủy cả đơn, trả slot, tạo HoanTien, không trừ uy tín
    assert client.post(f"/api/keo/{keo_id}/huy", headers=h2).status_code == 403
    r_cancel = client.post(f"/api/keo/{keo_id}/huy", headers=h1, json={"ly_do": "Ban dot xuat"})
    assert r_cancel.status_code == 200
    assert r_cancel.json()["trang_thai"] == TrangThaiKeo.DA_HUY.value
    db.expire_all()
    assert db.get(DatSan, ds.id).trang_thai == TrangThaiDatSan.DA_HUY
    assert db.scalar(select(KhungGioDat).where(KhungGioDat.id_dat_san == ds.id)).dang_giu is False
    assert db.scalar(select(HoanTien).where(HoanTien.id_giao_dich == gd.id)) is not None
    assert db.get(NguoiDung, p1.id).diem_uy_tin == 90


def test_huy_keo_duoi_8h_tru_uy_tin_va_loc_mui_gio_vn(client, db):
    from datetime import datetime, timezone

    owner = _make_user(db, name="ChuSan5", email="owner5@gmail.com", phone="0955111111", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Host5", email="host5@gmail.com", phone="0955222222", role=VaiTro.NGUOI_CHOI, rep=90)
    ds = _make_booking(db, owner, p1, offset_hours=30)
    db.add(KhungGioDat(id_dat_san=ds.id, id_san_con=ds.id_san_con, ngay=date.today(), gio_bat_dau=time(6, 0), don_gia=100000, dang_giu=True))
    gd = GiaoDich(
        id_dat_san=ds.id,
        loai=LoaiGiaoDich.COC,
        phuong_thuc=PhuongThucThanhToan.VNPAY,
        so_tien=100000,
        trang_thai=TrangThaiGiaoDich.THANH_CONG,
        thoi_diem_thanh_toan=now_utc(),
    )
    db.add(gd)
    db.commit()

    h1 = _auth(client, p1.email)
    keo_id = client.post(
        "/api/keo",
        headers=h1,
        json={"id_dat_san": ds.id, "ma_trinh_do": 8, "tong_so_nguoi": 4, "chi_phi_du_kien": 50000},
    ).json()["id"]

    # Mục 2: Kèo 06:00 sáng giờ VN (= 23:00 UTC hôm trước) vẫn lọc đúng theo ngày VN và gio_tu/gio_den
    ngay_vn = date(2027, 1, 10)
    db_ds = db.get(DatSan, ds.id)
    db_ds.bat_dau = datetime(2027, 1, 9, 23, 0, tzinfo=timezone.utc)   # 06:00 10/01 giờ VN
    db_ds.ket_thuc = datetime(2027, 1, 10, 1, 0, tzinfo=timezone.utc)  # 08:00 10/01 giờ VN
    db.commit()

    found = client.get(
        "/api/keo",
        params={"ngay": ngay_vn.isoformat(), "gio_tu": "05:30:00", "gio_den": "08:30:00"},
    ).json()
    assert any(k["id"] == keo_id for k in found)

    # Mục 1: Đưa mốc về còn 3 giờ (< 8h) -> hủy kèo: hủy cả đơn, không hoàn cọc, trừ 5 điểm uy tín
    db_ds.bat_dau = now_utc() + timedelta(hours=3)
    db_ds.ket_thuc = db_ds.bat_dau + timedelta(hours=2)
    db.commit()

    r_cancel = client.post(f"/api/keo/{keo_id}/huy", headers=h1)
    assert r_cancel.status_code == 200
    db.expire_all()
    assert db.get(DatSan, ds.id).trang_thai == TrangThaiDatSan.DA_HUY
    assert db.scalar(select(KhungGioDat).where(KhungGioDat.id_dat_san == ds.id)).dang_giu is False
    assert db.scalar(select(HoanTien).where(HoanTien.id_giao_dich == gd.id)) is None
    assert db.get(NguoiDung, p1.id).diem_uy_tin == 85


def test_khieu_nai_upload_anh(client, db):
    player = _make_user(db, name="UpAnh1", email="up1@gmail.com", phone="0951111111", role=VaiTro.NGUOI_CHOI)
    db.commit()
    hp = _auth(client, player.email)

    # Định dạng không hợp lệ -> 422
    r_bad = client.post(
        "/api/khieu-nai/upload-anh",
        headers=hp,
        files={"file": ("test.txt", b"hello", "text/plain")},
    )
    assert r_bad.status_code == 422

    # Mục 4: Giả mạo content_type image/png với nội dung script -> 422
    r_fake = client.post(
        "/api/khieu-nai/upload-anh",
        headers=hp,
        files={"file": ("evil.png", b"<script>alert(1)</script>", "image/png")},
    )
    assert r_fake.status_code == 422

    # PNG hợp lệ -> 201 trả đường dẫn private/khieu-nai/...
    r_ok = client.post(
        "/api/khieu-nai/upload-anh",
        headers=hp,
        files={"file": ("proof.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert r_ok.status_code == 201, r_ok.text
    assert r_ok.json()["duong_dan"].startswith("private/khieu-nai/")
