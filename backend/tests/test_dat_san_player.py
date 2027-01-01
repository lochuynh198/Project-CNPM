"""Integration tests cho UC-09 (Lịch sử đặt sân) & UC-10 (Hủy đặt sân phía Người chơi)."""
from datetime import date, time, timedelta

from sqlalchemy import select

from app.core.domain_enums import (
    LoaiDatSan, LoaiGiaoDich, LoaiSan, LyDoHoanTien, PhuongThucThanhToan,
    TrangThaiCoSo, TrangThaiDatSan, TrangThaiGiaoDich, TrangThaiKeo,
    TrangThaiSanCon, TrangThaiThanhVienKeo,
)
from app.core.security import hash_password, now_utc
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan, GiaoDich, HoanTien, KhungGioDat
from app.modules.keo.models import Keo, ThanhVienKeo
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, VaiTro
from app.modules.thong_bao.models import ThongBao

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


def _make_san(db, owner: NguoiDung) -> SanCon:
    cs = CoSoSan(
        id_chu_san=owner.id,
        ten="San Cau Long UC09",
        dia_chi="10 Le Loi",
        quan_huyen="Quan 1",
        vi_do=10.77,
        kinh_do=106.70,
        duong_dan_gpkd="uploads/gpkd.pdf",
        trang_thai=TrangThaiCoSo.DANG_HOAT_DONG,
    )
    db.add(cs)
    db.flush()
    sc = SanCon(
        id_co_so=cs.id,
        ten="San 1",
        loai_san=LoaiSan.TIEU_CHUAN,
        trang_thai=TrangThaiSanCon.HOAT_DONG,
    )
    db.add(sc)
    db.flush()
    return sc


def _make_booking(
    db,
    sc: SanCon,
    player: NguoiDung,
    *,
    code: str,
    offset_hours: int,
    slot_time: time = time(18, 0),
    status: TrangThaiDatSan = TrangThaiDatSan.DA_COC,
    with_deposit_tx: bool = True,
) -> tuple[DatSan, GiaoDich | None]:
    bat_dau = now_utc() + timedelta(hours=offset_hours)
    ds = DatSan(
        ma_dat_san=code,
        id_nguoi_dat=player.id,
        id_san_con=sc.id,
        loai_dat=LoaiDatSan.TRUC_TUYEN,
        bat_dau=bat_dau,
        ket_thuc=bat_dau + timedelta(hours=2),
        tong_tien=200000,
        tien_coc=100000,
        trang_thai=status,
        het_han_giu_cho=now_utc() + timedelta(minutes=15)
        if status == TrangThaiDatSan.CHO_THANH_TOAN_COC
        else None,
    )
    db.add(ds)
    db.flush()
    db.add(
        KhungGioDat(
            id_dat_san=ds.id,
            id_san_con=sc.id,
            ngay=date.today(),
            gio_bat_dau=slot_time,
            don_gia=100000,
            dang_giu=True,
        )
    )
    gd = None
    if with_deposit_tx and status == TrangThaiDatSan.DA_COC:
        gd = GiaoDich(
            id_dat_san=ds.id,
            loai=LoaiGiaoDich.COC,
            phuong_thuc=PhuongThucThanhToan.VNPAY,
            so_tien=100000,
            trang_thai=TrangThaiGiaoDich.THANH_CONG,
            thoi_diem_thanh_toan=now_utc(),
        )
        db.add(gd)
        db.flush()
    db.commit()
    return ds, gd


def test_uc09_lich_su_va_chi_tiet_dat_san(client, db):
    owner = _make_user(db, name="Owner09", email="o09@gmail.com", phone="0901000001", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Player09A", email="p09a@gmail.com", phone="0901000002", role=VaiTro.NGUOI_CHOI)
    p2 = _make_user(db, name="Player09B", email="p09b@gmail.com", phone="0901000003", role=VaiTro.NGUOI_CHOI)
    sc = _make_san(db, owner)
    ds1, _ = _make_booking(db, sc, p1, code="DS-09-001", offset_hours=24, slot_time=time(18, 0), status=TrangThaiDatSan.DA_COC)
    _make_booking(db, sc, p1, code="DS-09-002", offset_hours=12, slot_time=time(19, 0), status=TrangThaiDatSan.CHO_THANH_TOAN_COC, with_deposit_tx=False)
    ds_other, _ = _make_booking(db, sc, p2, code="DS-09-003", offset_hours=24, slot_time=time(20, 0), status=TrangThaiDatSan.DA_COC)

    h1 = _auth(client, p1.email)
    # Danh sách chỉ trả đơn của p1
    r_list = client.get("/api/dat-san/cua-toi", headers=h1)
    assert r_list.status_code == 200
    body = r_list.json()
    assert body["total"] == 2
    assert all(item["ten_co_so"] == "San Cau Long UC09" for item in body["items"])

    # Mục 6: page hoặc id_dat_san quá lớn trả 422 thay vì 503
    assert client.get("/api/dat-san/cua-toi", headers=h1, params={"page": 999999999}).status_code == 422
    assert client.get("/api/dat-san/cua-toi/999999999999999999999999", headers=h1).status_code == 422

    # Lọc theo trạng thái
    r_filt = client.get("/api/dat-san/cua-toi", headers=h1, params={"trang_thai": TrangThaiDatSan.DA_COC.value})
    assert r_filt.status_code == 200 and r_filt.json()["total"] == 1

    # Chi tiết đơn của mình thành công; xem đơn người khác bị chặn 403
    r_det = client.get(f"/api/dat-san/cua-toi/{ds1.id}", headers=h1)
    assert r_det.status_code == 200
    assert len(r_det.json()["khung_gio"]) == 1
    assert client.get(f"/api/dat-san/cua-toi/{ds_other.id}", headers=h1).status_code == 403


def test_uc10_huy_truoc_8h_hoan_coc_va_huy_keo(client, db):
    owner = _make_user(db, name="Owner10", email="o10@gmail.com", phone="0902000001", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Host10", email="h10@gmail.com", phone="0902000002", role=VaiTro.NGUOI_CHOI, rep=90)
    p2 = _make_user(db, name="Mem10", email="m10@gmail.com", phone="0902000003", role=VaiTro.NGUOI_CHOI, rep=90)
    sc = _make_san(db, owner)
    ds, gd = _make_booking(db, sc, p1, code="DS-10-001", offset_hours=12)

    # Gắn 1 kèo đang tuyển với thành viên p2
    keo = Keo(
        id_dat_san=ds.id,
        id_nguoi_tao=p1.id,
        ma_trinh_do=8,
        tong_so_nguoi=4,
        trang_thai=TrangThaiKeo.DANG_TUYEN,
    )
    db.add(keo)
    db.flush()
    db.add(ThanhVienKeo(id_keo=keo.id, id_nguoi_choi=p1.id, trang_thai=TrangThaiThanhVienKeo.THAM_GIA))
    db.add(ThanhVienKeo(id_keo=keo.id, id_nguoi_choi=p2.id, trang_thai=TrangThaiThanhVienKeo.THAM_GIA))
    db.commit()

    h1 = _auth(client, p1.email)
    h2 = _auth(client, p2.email)

    # Người khác không được hủy đơn của p1
    assert client.post(f"/api/dat-san/{ds.id}/huy", headers=h2).status_code == 403

    # Hủy trước 8h -> hoàn 100% cọc, không trừ uy tín, giải phóng slot, hủy kèo & báo p2
    r = client.post(f"/api/dat-san/{ds.id}/huy", headers=h1, json={"ly_do_huy": "Doi ke hoach"})
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["duoc_hoan_coc"] is True
    assert res["so_tien_hoan"] == 100000
    assert res["bi_tru_diem_uy_tin"] is False
    assert res["diem_uy_tin_moi"] == 90

    db.expire_all()
    assert db.scalar(select(KhungGioDat).where(KhungGioDat.id_dat_san == ds.id)).dang_giu is False
    ht = db.scalar(select(HoanTien).where(HoanTien.id_giao_dich == gd.id))
    assert ht is not None and ht.ly_do == LyDoHoanTien.HUY_HOP_LE
    assert db.get(Keo, keo.id).trang_thai == TrangThaiKeo.DA_HUY
    assert db.scalar(select(ThongBao).where(ThongBao.id_nguoi_nhan == p2.id)) is not None


def test_uc10_huy_duoi_8h_tru_uy_tin_va_khoa_neu_ve_0(client, db):
    owner = _make_user(db, name="Owner10B", email="o10b@gmail.com", phone="0903000001", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Player10B", email="p10b@gmail.com", phone="0903000002", role=VaiTro.NGUOI_CHOI, rep=5)
    sc = _make_san(db, owner)
    ds, gd = _make_booking(db, sc, p1, code="DS-10-002", offset_hours=4)

    h1 = _auth(client, p1.email)
    r = client.post(f"/api/dat-san/{ds.id}/huy", headers=h1)
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["duoc_hoan_coc"] is False
    assert res["so_tien_hoan"] == 0
    assert res["bi_tru_diem_uy_tin"] is True
    assert res["diem_uy_tin_moi"] == 0

    db.expire_all()
    assert db.scalar(select(HoanTien).where(HoanTien.id_giao_dich == gd.id)) is None
    assert db.get(NguoiDung, p1.id).trang_thai == TrangThaiTaiKhoan.KHOA_VINH_VIEN


def test_uc10_thieu_giao_dich_coc_khong_huy_don_va_ly_do_trang(client, db):
    owner = _make_user(db, name="Owner10C", email="o10c@gmail.com", phone="0904000001", role=VaiTro.CHU_SAN)
    p1 = _make_user(db, name="Player10C", email="p10c@gmail.com", phone="0904000002", role=VaiTro.NGUOI_CHOI, rep=90)
    sc = _make_san(db, owner)
    ds_no_tx, _ = _make_booking(db, sc, p1, code="DS-10-003", offset_hours=12, slot_time=time(17, 0), with_deposit_tx=False)
    ds_hold, _ = _make_booking(
        db, sc, p1, code="DS-10-004", offset_hours=12, slot_time=time(18, 0),
        status=TrangThaiDatSan.CHO_THANH_TOAN_COC, with_deposit_tx=False,
    )

    h1 = _auth(client, p1.email)
    # Mục 4: Đơn DA_COC thiếu giao dịch cọc -> trả 409 và KHÔNG hủy đơn
    assert client.post(f"/api/dat-san/{ds_no_tx.id}/huy", headers=h1).status_code == 409
    db.expire_all()
    assert db.get(DatSan, ds_no_tx.id).trang_thai == TrangThaiDatSan.DA_COC

    # Mục 7: Lý do hủy toàn khoảng trắng -> lưu None thay vì ""
    assert client.post(f"/api/dat-san/{ds_hold.id}/huy", headers=h1, json={"ly_do_huy": "   "}).status_code == 200
    db.expire_all()
    assert db.get(DatSan, ds_hold.id).ly_do_huy is None
