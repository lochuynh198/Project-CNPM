from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.domain_enums import LoaiDatSan, LoaiNgay, LoaiSan, TrangThaiCoSo, TrangThaiDatSan
from app.core.security import create_access_token, hash_password
from app.modules.co_so.models import (
    AnhCoSo,
    BangGia,
    CoSoSan,
    SanCon,
    TienIch,
    co_so_tien_ich,
)
from app.modules.dat_san.models import DatSan
from app.modules.khieu_nai.models import LichSuKhoaTaiKhoan
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, VaiTro


def _seed_sample_courts(db):
    chu_san = NguoiDung(
        email="chusan@gmail.com",
        ten_hien_thi="ChuSan1",
        so_dien_thoai="0901112233",
        vai_tro=VaiTro.CHU_SAN,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(chu_san)
    db.flush()

    tien_ich_map = {t.ten: t for t in db.scalars(select(TienIch))}

    cs1 = CoSoSan(
        id_chu_san=chu_san.id,
        ten="Sân Cầu Lông Phú Thọ",
        dia_chi="215 Lý Thường Kiệt, Phường 15",
        quan_huyen="Quận 11",
        vi_do=Decimal("10.768500"),
        kinh_do=Decimal("106.657200"),
        so_dien_thoai="0909000111",
        mo_ta="Sân rộng, thoáng mát",
        gio_mo=time(5, 0),
        gio_dong=time(22, 0),
        duong_dan_gpkd="/uploads/gpkd1.pdf",
        trang_thai=TrangThaiCoSo.DANG_HOAT_DONG,
    )
    cs2 = CoSoSan(
        id_chu_san=chu_san.id,
        ten="CLB Cầu Lông Bình Thạnh",
        dia_chi="120 Xô Viết Nghệ Tĩnh",
        quan_huyen="Bình Thạnh",
        vi_do=Decimal("10.801200"),
        kinh_do=Decimal("106.711500"),
        gio_mo=time(6, 0),
        gio_dong=time(21, 0),
        duong_dan_gpkd="/uploads/gpkd2.pdf",
        trang_thai=TrangThaiCoSo.DANG_HOAT_DONG,
    )
    cs_cho_duyet = CoSoSan(
        id_chu_san=chu_san.id,
        ten="Sân Chưa Duyệt",
        dia_chi="99 Nguyễn Huệ",
        quan_huyen="Quận 1",
        vi_do=Decimal("10.774000"),
        kinh_do=Decimal("106.703000"),
        duong_dan_gpkd="/uploads/gpkd3.pdf",
        trang_thai=TrangThaiCoSo.CHO_DUYET,
    )
    db.add_all([cs1, cs2, cs_cho_duyet])
    db.flush()

    db.add_all([
        AnhCoSo(id_co_so=cs1.id, duong_dan="/img/cs1-a.jpg", thu_tu=1),
        AnhCoSo(id_co_so=cs1.id, duong_dan="/img/cs1-b.jpg", thu_tu=2),
        SanCon(id_co_so=cs1.id, ten="Sân 1", loai_san=LoaiSan.TIEU_CHUAN),
        SanCon(id_co_so=cs1.id, ten="Sân VIP", loai_san=LoaiSan.VIP),
        BangGia(
            id_co_so=cs1.id,
            loai_san=LoaiSan.TIEU_CHUAN,
            loai_ngay=LoaiNgay.NGAY_THUONG,
            gio_bat_dau=time(5, 0),
            gio_ket_thuc=time(17, 0),
            don_gia_co_ban=80000,
        ),
        BangGia(
            id_co_so=cs1.id,
            loai_san=LoaiSan.VIP,
            loai_ngay=LoaiNgay.CUOI_TUAN,
            gio_bat_dau=time(17, 0),
            gio_ket_thuc=time(22, 0),
            don_gia_co_ban=120000,
        ),
        BangGia(
            id_co_so=cs2.id,
            loai_san=LoaiSan.TIEU_CHUAN,
            loai_ngay=LoaiNgay.NGAY_THUONG,
            gio_bat_dau=time(6, 0),
            gio_ket_thuc=time(21, 0),
            don_gia_co_ban=60000,
        ),
    ])

    db.execute(
        co_so_tien_ich.insert(),
        [
            {"id_co_so": cs1.id, "id_tien_ich": tien_ich_map["Wifi"].id},
            {"id_co_so": cs1.id, "id_tien_ich": tien_ich_map["Máy lạnh"].id},
            {"id_co_so": cs2.id, "id_tien_ich": tien_ich_map["Wifi"].id},
        ],
    )
    db.commit()
    return cs1, cs2, cs_cho_duyet, tien_ich_map


def test_danh_sach_tien_ich(client):
    r = client.get("/api/tien-ich")
    assert r.status_code == 200
    names = [item["ten"] for item in r.json()]
    assert names == ["Bãi đỗ xe", "Wifi", "Căng tin", "Máy lạnh", "Phòng thay đồ"]


def test_tim_kiem_co_so_va_bo_loc(client, db):
    cs1, cs2, _, tien_ich_map = _seed_sample_courts(db)

    r = client.get("/api/co-so")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert {item["id"] for item in body["items"]} == {cs1.id, cs2.id}

    # Lọc theo từ khóa
    r_kw = client.get("/api/co-so", params={"tu_khoa": "Phú Thọ"})
    assert r_kw.status_code == 200
    assert [i["id"] for i in r_kw.json()["items"]] == [cs1.id]

    # Lọc theo quận/huyện
    r_qh = client.get("/api/co-so", params={"quan_huyen": "Bình Thạnh"})
    assert r_qh.status_code == 200
    assert [i["id"] for i in r_qh.json()["items"]] == [cs2.id]

    # Lọc theo khoảng giá
    r_gia = client.get("/api/co-so", params={"gia_tu": 70000, "gia_den": 130000})
    assert r_gia.status_code == 200
    assert [i["id"] for i in r_gia.json()["items"]] == [cs1.id]

    # Lọc theo khung giờ (05:30 chỉ cs1 mở)
    r_gio = client.get("/api/co-so", params={"khung_gio": "05:30:00"})
    assert r_gio.status_code == 200
    assert [i["id"] for i in r_gio.json()["items"]] == [cs1.id]

    # Lọc theo tiện ích (Wifi + Máy lạnh -> chỉ cs1)
    r_ti = client.get(
        "/api/co-so",
        params=[
            ("tien_ich_ids", tien_ich_map["Wifi"].id),
            ("tien_ich_ids", tien_ich_map["Máy lạnh"].id),
        ],
    )
    assert r_ti.status_code == 200
    assert [i["id"] for i in r_ti.json()["items"]] == [cs1.id]


    # Tìm từ khóa "%" không được trả về tất cả sân
    r_pct = client.get("/api/co-so", params={"tu_khoa": "%"})
    assert r_pct.status_code == 200
    assert r_pct.json()["total"] == 0

    # Sắp xếp gần nhất theo vi_do, kinh_do (gần cs2 hơn -> cs2 đứng trước)
    r_near = client.get("/api/co-so", params={"vi_do": 10.8012, "kinh_do": 106.7115})
    assert r_near.status_code == 200
    assert [i["id"] for i in r_near.json()["items"]] == [cs2.id, cs1.id]

    # Giờ có múi giờ Z -> 422
    assert client.get("/api/co-so", params={"khung_gio": "06:00Z"}).status_code == 422


def test_tim_kiem_gia_tu_lon_hon_gia_den(client):
    r = client.get("/api/co-so", params={"gia_tu": 100000, "gia_den": 50000})
    assert r.status_code == 422
    assert r.json()["code"] == "DU_LIEU_KHONG_HOP_LE"


def test_chi_tiet_co_so(client, db):
    cs1, _, cs_cho_duyet, _ = _seed_sample_courts(db)

    r = client.get(f"/api/co-so/{cs1.id}")
    assert r.status_code == 200
    data = r.json()
    assert data["ten"] == "Sân Cầu Lông Phú Thọ"
    assert len(data["anh"]) == 2
    assert len(data["san_con"]) == 2
    assert len(data["bang_gia"]) == 2
    assert {t["ten"] for t in data["tien_ich"]} == {"Wifi", "Máy lạnh"}

    # Cụm sân chưa duyệt hoặc không tồn tại -> 404
    assert client.get(f"/api/co-so/{cs_cho_duyet.id}").status_code == 404
    assert client.get("/api/co-so/999999").status_code == 404


def _auth_headers(user: NguoiDung) -> dict[str, str]:
    token = create_access_token(user.id, user.vai_tro.value, user.mat_khau_hash)
    return {"Authorization": f"Bearer {token}"}


def _tao_chu_san(db, email="owner@gmail.com", sdt="0908887766") -> NguoiDung:
    user = NguoiDung(
        email=email,
        ten_hien_thi="OwnerTest",
        so_dien_thoai=sdt,
        vai_tro=VaiTro.CHU_SAN,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_chu_san_dang_ky_co_so_uc23(client, db):
    chu_san = _tao_chu_san(db)
    tien_ich_ids = [t.id for t in db.scalars(select(TienIch).limit(2))]

    r = client.post(
        "/api/chu-san/co-so",
        headers=_auth_headers(chu_san),
        json={
            "ten": "Sân Cầu Lông Tân Bình",
            "dia_chi": "12 Cộng Hòa",
            "quan_huyen": "Tân Bình",
            "vi_do": "10.801000",
            "kinh_do": "106.652000",
            "so_dien_thoai": "0901234567",
            "mo_ta": "Sân mới khai trương",
            "gio_mo": "05:00",
            "gio_dong": "22:00",
            "duong_dan_gpkd": "/uploads/gpkd-tb.pdf",
            "so_san_con": 3,
            "tien_ich_ids": tien_ich_ids,
            "anh_duong_dan": ["/uploads/tb-1.jpg"],
        },
    )
    assert r.status_code == 201
    data = r.json()
    assert data["trang_thai"] == "CHO_DUYET"
    assert len(data["san_con"]) == 3
    assert [s["ten"] for s in data["san_con"]] == ["Sân 1", "Sân 2", "Sân 3"]
    assert len(data["tien_ich"]) == 2
    assert len(data["anh"]) == 1


def test_chu_san_quan_ly_co_so_va_san_con_uc17(client, db):
    cs1, _, cs_cho_duyet, tien_ich_map = _seed_sample_courts(db)
    chu_san = db.scalar(select(NguoiDung).where(NguoiDung.email == "chusan@gmail.com"))
    headers = _auth_headers(chu_san)

    # Danh sách cơ sở của tôi
    r_list = client.get("/api/chu-san/co-so", headers=headers)
    assert r_list.status_code == 200
    assert len(r_list.json()) == 3

    # Không cho sửa cơ sở chưa duyệt
    r_block = client.patch(
        f"/api/chu-san/co-so/{cs_cho_duyet.id}",
        headers=headers,
        json={
            "ten": "Đổi tên",
            "dia_chi": "99 Nguyễn Huệ",
            "quan_huyen": "Quận 1",
            "gio_mo": "05:00",
            "gio_dong": "22:00",
        },
    )
    assert r_block.status_code == 400

    # Cập nhật thông tin cơ sở đang hoạt động
    r_upd = client.patch(
        f"/api/chu-san/co-so/{cs1.id}",
        headers=headers,
        json={
            "ten": "Sân Cầu Lông Phú Thọ Mới",
            "dia_chi": "215 Lý Thường Kiệt",
            "quan_huyen": "Quận 11",
            "so_dien_thoai": "0909000111",
            "mo_ta": "Đã nâng cấp thảm",
            "gio_mo": "05:30",
            "gio_dong": "21:30",
            "tien_ich_ids": [tien_ich_map["Wifi"].id],
            "anh_duong_dan": ["/img/new.jpg"],
        },
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["ten"] == "Sân Cầu Lông Phú Thọ Mới"
    assert len(r_upd.json()["anh"]) == 1

    # PATCH không gửi tien_ich_ids / anh_duong_dan -> giữ nguyên ảnh và tiện ích cũ + cập nhật vị trí
    r_upd_keep = client.patch(
        f"/api/chu-san/co-so/{cs1.id}",
        headers=headers,
        json={
            "ten": "Sân Cầu Lông Phú Thọ Mới",
            "dia_chi": "215 Lý Thường Kiệt",
            "quan_huyen": "Quận 11",
            "gio_mo": "05:30",
            "gio_dong": "21:30",
            "vi_do": "10.770000",
            "kinh_do": "106.660000",
        },
    )
    assert r_upd_keep.status_code == 200
    assert len(r_upd_keep.json()["anh"]) == 1
    assert len(r_upd_keep.json()["tien_ich"]) == 1
    assert float(r_upd_keep.json()["vi_do"]) == 10.77

    # Chủ sân khác thao tác -> 403 Forbidden
    other_owner = _tao_chu_san(db, email="other@gmail.com", sdt="0907776655")
    r_403 = client.patch(
        f"/api/chu-san/co-so/{cs1.id}",
        headers=_auth_headers(other_owner),
        json={
            "ten": "Hack",
            "dia_chi": "123",
            "quan_huyen": "Quận 1",
            "gio_mo": "06:00",
            "gio_dong": "21:00",
        },
    )
    assert r_403.status_code == 403

    # Thêm sân con mới & kiểm tra trùng tên
    r_add = client.post(
        f"/api/chu-san/co-so/{cs1.id}/san-con",
        headers=headers,
        json={"ten": "Sân 2", "loai_san": "TIEU_CHUAN", "mo_ta": "Thảm PVC"},
    )
    assert r_add.status_code == 201
    assert len(r_add.json()["san_con"]) == 3

    r_dup = client.post(
        f"/api/chu-san/co-so/{cs1.id}/san-con",
        headers=headers,
        json={"ten": "sân 2", "loai_san": "TIEU_CHUAN"},
    )
    assert r_dup.status_code == 409

    # Tạo lịch đặt sắp tới cho Sân 1 -> chặn chuyển BAO_TRI (409)
    san_1 = next(s for s in r_add.json()["san_con"] if s["ten"] == "Sân 1")
    nguoi_choi = NguoiDung(
        email="player@gmail.com",
        ten_hien_thi="Player",
        so_dien_thoai="0903334455",
        vai_tro=VaiTro.NGUOI_CHOI,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(nguoi_choi)
    db.flush()
    now = datetime.now(timezone.utc)
    db.add(
        DatSan(
            ma_dat_san="DS-TEST-01",
            id_nguoi_dat=nguoi_choi.id,
            id_san_con=san_1["id"],
            loai_dat=LoaiDatSan.TRUC_TUYEN,
            bat_dau=now + timedelta(hours=2),
            ket_thuc=now + timedelta(hours=3),
            tong_tien=100000,
            tien_coc=50000,
            trang_thai=TrangThaiDatSan.DA_COC,
        )
    )
    db.commit()

    r_maint_409 = client.patch(
        f"/api/chu-san/co-so/{cs1.id}/san-con/{san_1['id']}/trang-thai",
        headers=headers,
        json={"trang_thai": "BAO_TRI"},
    )
    assert r_maint_409.status_code == 409

    # Sân 2 có đơn chờ thanh toán đã HẾT HẠN giữ chỗ -> vẫn chuyển BAO_TRI thành công
    san_2 = next(s for s in r_add.json()["san_con"] if s["ten"] == "Sân 2")
    db.add(
        DatSan(
            ma_dat_san="DS-EXPIRED-01",
            id_nguoi_dat=nguoi_choi.id,
            id_san_con=san_2["id"],
            loai_dat=LoaiDatSan.TRUC_TUYEN,
            bat_dau=now + timedelta(hours=2),
            ket_thuc=now + timedelta(hours=3),
            tong_tien=100000,
            tien_coc=50000,
            trang_thai=TrangThaiDatSan.CHO_THANH_TOAN_COC,
            het_han_giu_cho=now - timedelta(minutes=5),
        )
    )
    db.commit()

    r_maint_ok = client.patch(
        f"/api/chu-san/co-so/{cs1.id}/san-con/{san_2['id']}/trang-thai",
        headers=headers,
        json={"trang_thai": "BAO_TRI"},
    )
    assert r_maint_ok.status_code == 200
    assert next(s for s in r_maint_ok.json()["san_con"] if s["id"] == san_2["id"])["trang_thai"] == "BAO_TRI"


def _tao_admin(db) -> NguoiDung:
    admin = NguoiDung(
        email="admin@gmail.com",
        ten_hien_thi="AdminTest",
        so_dien_thoai="0909998877",
        vai_tro=VaiTro.ADMIN,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def test_admin_duyet_co_so_uc25(client, db):
    cs1, _, cs_cho_duyet, _ = _seed_sample_courts(db)
    admin = _tao_admin(db)
    headers = _auth_headers(admin)

    r_list = client.get("/api/admin/co-so", headers=headers, params={"trang_thai": "CHO_DUYET"})
    assert r_list.status_code == 200
    assert [i["id"] for i in r_list.json()["items"]] == [cs_cho_duyet.id]
    assert r_list.json()["items"][0]["email_chu_san"] == "chusan@gmail.com"

    # Từ chối thiếu lý do -> 422
    r_no_reason = client.patch(
        f"/api/admin/co-so/{cs_cho_duyet.id}/duyet",
        headers=headers,
        json={"hanh_dong": "TU_CHOI"},
    )
    assert r_no_reason.status_code == 422

    # Phê duyệt cơ sở chờ duyệt -> DANG_HOAT_DONG
    r_approve = client.patch(
        f"/api/admin/co-so/{cs_cho_duyet.id}/duyet",
        headers=headers,
        json={"hanh_dong": "PHE_DUYET"},
    )
    assert r_approve.status_code == 200
    assert r_approve.json()["trang_thai"] == "DANG_HOAT_DONG"

    # Đình chỉ cs1 kèm lý do -> BI_DINH_CHI, sau đó MO_LAI -> DANG_HOAT_DONG
    r_suspend = client.patch(
        f"/api/admin/co-so/{cs1.id}/duyet",
        headers=headers,
        json={"hanh_dong": "DINH_CHI", "ly_do": "Vi phạm quy định an toàn"},
    )
    assert r_suspend.status_code == 200
    assert r_suspend.json()["trang_thai"] == "BI_DINH_CHI"

    r_reopen = client.patch(
        f"/api/admin/co-so/{cs1.id}/duyet",
        headers=headers,
        json={"hanh_dong": "MO_LAI"},
    )
    assert r_reopen.status_code == 200
    assert r_reopen.json()["trang_thai"] == "DANG_HOAT_DONG"


def test_admin_quan_ly_nguoi_dung_uc26(client, db):
    admin = _tao_admin(db)
    headers = _auth_headers(admin)

    p_low = NguoiDung(
        email="low@gmail.com",
        ten_hien_thi="LowRep",
        so_dien_thoai="0901110001",
        vai_tro=VaiTro.NGUOI_CHOI,
        diem_uy_tin=45,
        mat_khau_hash=hash_password("Aa123456"),
    )
    p_high = NguoiDung(
        email="high@gmail.com",
        ten_hien_thi="HighRep",
        so_dien_thoai="0901110002",
        vai_tro=VaiTro.NGUOI_CHOI,
        diem_uy_tin=90,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add_all([p_low, p_high])
    db.commit()
    db.refresh(p_low)

    r_low = client.get("/api/admin/nguoi-dung", headers=headers, params={"uy_tin_duoi_60": True})
    assert r_low.status_code == 200
    assert [u["id"] for u in r_low.json()["items"]] == [p_low.id]

    # Tạm khóa 7 ngày -> chặn chuyển thẳng sang KHOA_VINH_VIEN -> mở khóa -> ghi lịch sử
    r_lock = client.patch(
        f"/api/admin/nguoi-dung/{p_low.id}/trang-thai",
        headers=headers,
        json={"hanh_dong": "TAM_KHOA_7_NGAY", "ly_do": "Bom kèo nhiều lần"},
    )
    assert r_lock.status_code == 200
    assert r_lock.json()["trang_thai"] == "TAM_KHOA"
    assert r_lock.json()["khoa_den"] is not None

    r_perm_blocked = client.patch(
        f"/api/admin/nguoi-dung/{p_low.id}/trang-thai",
        headers=headers,
        json={"hanh_dong": "KHOA_VINH_VIEN", "ly_do": "Khóa thẳng"},
    )
    assert r_perm_blocked.status_code == 400

    r_unlock = client.patch(
        f"/api/admin/nguoi-dung/{p_low.id}/trang-thai",
        headers=headers,
        json={"hanh_dong": "MO_KHOA"},
    )
    assert r_unlock.status_code == 200
    assert r_unlock.json()["trang_thai"] == "HOAT_DONG"
    assert r_unlock.json()["khoa_den"] is None

    logs = list(db.scalars(select(LichSuKhoaTaiKhoan).where(LichSuKhoaTaiKhoan.id_nguoi_dung == p_low.id)))
    assert len(logs) == 2

    # Mở khóa có điều kiện cho người chơi có diem_uy_tin = 0
    p_zero = NguoiDung(
        email="zero@gmail.com",
        ten_hien_thi="ZeroRep",
        so_dien_thoai="0901110003",
        vai_tro=VaiTro.NGUOI_CHOI,
        diem_uy_tin=0,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(p_zero)
    db.commit()
    db.refresh(p_zero)
    r_unlock_zero = client.patch(
        f"/api/admin/nguoi-dung/{p_zero.id}/trang-thai",
        headers=headers,
        json={"hanh_dong": "MO_KHOA", "ly_do": "Mở khóa có điều kiện"},
    )
    assert r_unlock_zero.status_code == 200
    assert r_unlock_zero.json()["diem_uy_tin"] == 1

    # Tài khoản TAM_KHOA đã hết hạn khoa_den -> cho phép khóa lại
    p_expired = NguoiDung(
        email="exp@gmail.com",
        ten_hien_thi="ExpiredLock",
        so_dien_thoai="0901110004",
        vai_tro=VaiTro.NGUOI_CHOI,
        trang_thai=TrangThaiTaiKhoan.TAM_KHOA,
        khoa_den=datetime.now(timezone.utc) - timedelta(hours=1),
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(p_expired)
    db.commit()
    db.refresh(p_expired)
    r_relock = client.patch(
        f"/api/admin/nguoi-dung/{p_expired.id}/trang-thai",
        headers=headers,
        json={"hanh_dong": "TAM_KHOA_7_NGAY", "ly_do": "Tái phạm"},
    )
    assert r_relock.status_code == 200
    assert r_relock.json()["trang_thai"] == "TAM_KHOA"

    # Không cho tự khóa Admin
    r_self = client.patch(
        f"/api/admin/nguoi-dung/{admin.id}/trang-thai",
        headers=headers,
        json={"hanh_dong": "KHOA_VINH_VIEN", "ly_do": "Test"},
    )
    assert r_self.status_code == 400


def test_chu_san_cau_hinh_bang_gia_uc18(client, db):
    cs1, _, _, _ = _seed_sample_courts(db)
    chu_san = db.scalar(select(NguoiDung).where(NguoiDung.email == "chusan@gmail.com"))
    headers = _auth_headers(chu_san)

    # Thêm khung giá mới (không chồng)
    r_add = client.post(
        f"/api/chu-san/co-so/{cs1.id}/bang-gia",
        headers=headers,
        json={
            "loai_san": "TIEU_CHUAN",
            "loai_ngay": "NGAY_THUONG",
            "gio_bat_dau": "17:00",
            "gio_ket_thuc": "22:00",
            "don_gia_co_ban": 100000,
            "he_so_gia": "1.20",
        },
    )
    assert r_add.status_code == 201
    bg_id = r_add.json()["id"]

    # Chồng khung giờ 05:00-17:00 đã có -> 409
    r_overlap = client.post(
        f"/api/chu-san/co-so/{cs1.id}/bang-gia",
        headers=headers,
        json={
            "loai_san": "TIEU_CHUAN",
            "loai_ngay": "NGAY_THUONG",
            "gio_bat_dau": "10:00",
            "gio_ket_thuc": "12:00",
            "don_gia_co_ban": 80000,
        },
    )
    assert r_overlap.status_code == 409

    # Cập nhật tạo phiên bản mới & đóng bản ghi cũ; xóa chỉ đóng hieu_luc_den
    r_upd = client.patch(
        f"/api/chu-san/co-so/{cs1.id}/bang-gia/{bg_id}",
        headers=headers,
        json={
            "loai_san": "TIEU_CHUAN",
            "loai_ngay": "NGAY_THUONG",
            "gio_bat_dau": "17:00",
            "gio_ket_thuc": "22:00",
            "don_gia_co_ban": 104000,
            "he_so_gia": "1.00",
        },
    )
    assert r_upd.status_code == 200
    new_bg_id = r_upd.json()["id"]
    assert new_bg_id != bg_id
    assert r_upd.json()["don_gia_co_ban"] == 104000
    old_bg = db.get(BangGia, bg_id)
    assert old_bg.hieu_luc_den is not None

    assert client.delete(f"/api/chu-san/co-so/{cs1.id}/bang-gia/{new_bg_id}", headers=headers).status_code == 204
    closed_bg = db.get(BangGia, new_bg_id)
    assert closed_bg is not None and closed_bg.hieu_luc_den is not None


def test_chu_san_upload_anh_va_gpkd(client, db):
    chu_san = _tao_chu_san(db, email="upload_owner@gmail.com", sdt="0906665544")
    headers = _auth_headers(chu_san)

    r_gpkd = client.post(
        "/api/chu-san/upload",
        headers=headers,
        data={"loai": "gpkd"},
        files={"file": ("gpkd.pdf", b"%PDF-1.4 sample", "application/pdf")},
    )
    assert r_gpkd.status_code == 200
    assert r_gpkd.json()["duong_dan"].startswith("/uploads/gpkd/")

    r_bad = client.post(
        "/api/chu-san/upload",
        headers=headers,
        data={"loai": "anh_san"},
        files={"file": ("doc.pdf", b"%PDF-1.4", "application/pdf")},
    )
    assert r_bad.status_code == 422


def test_admin_chi_tiet_nguoi_dung_uc26(client, db):
    admin = _tao_admin(db)
    player = NguoiDung(
        email="detail@gmail.com",
        ten_hien_thi="DetailUser",
        so_dien_thoai="0901110099",
        vai_tro=VaiTro.NGUOI_CHOI,
        mat_khau_hash=hash_password("Aa123456"),
    )
    db.add(player)
    db.commit()
    db.refresh(player)

    r = client.get(f"/api/admin/nguoi-dung/{player.id}", headers=_auth_headers(admin))
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "detail@gmail.com"
    assert "lich_su_uy_tin" in body
    assert "lich_su_dat_san" in body
    assert "lich_su_keo" in body
    assert "lich_su_khoa" in body

