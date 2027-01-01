from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from app.core.domain_enums import (
    LoaiDatSan,
    LoaiNgay,
    LoaiSan,
    TrangThaiCoSo,
    TrangThaiDatSan,
    TrangThaiSanCon,
)
from app.modules.co_so.models import BangGia, CoSoSan, NgayLe, SanCon
from app.modules.dat_san.models import DatSan, KhungGioDat
from app.modules.dat_san.schedule_service import (
    VIETNAM_TZ,
    tinh_tong_tien_va_tien_coc,
)
from app.modules.tai_khoan.models import NguoiDung, VaiTro


def _ngay_tuong_lai(db) -> date:
    today = datetime.now(timezone.utc).astimezone(VIETNAM_TZ).date()
    return next(
        candidate
        for delta in range(1, 31)
        if (candidate := today + timedelta(days=delta)).weekday() < 5
        and db.get(NgayLe, candidate) is None
    )


def _tao_co_so_va_bang_gia(db):
    chu_san = NguoiDung(
        email="schedule-owner@gmail.com",
        ten_hien_thi="ChuSanSchedule",
        so_dien_thoai="0901234001",
        vai_tro=VaiTro.CHU_SAN,
        mat_khau_hash="x" * 60,
    )
    db.add(chu_san)
    db.flush()

    co_so = CoSoSan(
        id_chu_san=chu_san.id,
        ten="Sân UC06",
        dia_chi="1 Đường Test",
        quan_huyen="Quận 1",
        vi_do=Decimal("10.000000"),
        kinh_do=Decimal("106.000000"),
        gio_mo=time(5, 0),
        gio_dong=time(22, 0),
        duong_dan_gpkd="/uploads/gpkd.pdf",
        trang_thai=TrangThaiCoSo.DANG_HOAT_DONG,
    )
    db.add(co_so)
    db.flush()

    san = SanCon(
        id_co_so=co_so.id,
        ten="Sân 1",
        loai_san=LoaiSan.TIEU_CHUAN,
        trang_thai=TrangThaiSanCon.HOAT_DONG,
    )
    db.add(san)
    db.flush()

    now = datetime.now(timezone.utc)
    for loai_ngay, don_gia in (
        (LoaiNgay.NGAY_THUONG, 100_000),
        (LoaiNgay.CUOI_TUAN, 120_000),
    ):
        db.add_all(
            [
                BangGia(
                    id_co_so=co_so.id,
                    loai_san=LoaiSan.TIEU_CHUAN,
                    loai_ngay=loai_ngay,
                    gio_bat_dau=time(5, 0),
                    gio_ket_thuc=time(17, 0),
                    don_gia_co_ban=don_gia,
                    he_so_gia=Decimal("1.00"),
                    thoi_diem_hieu_luc=now,
                ),
                BangGia(
                    id_co_so=co_so.id,
                    loai_san=LoaiSan.TIEU_CHUAN,
                    loai_ngay=loai_ngay,
                    gio_bat_dau=time(17, 0),
                    gio_ket_thuc=time(22, 0),
                    don_gia_co_ban=don_gia,
                    he_so_gia=Decimal("1.50"),
                    thoi_diem_hieu_luc=now,
                ),
            ]
        )
    db.commit()
    return co_so, san


def test_lich_34_khung_gio_va_gia_vat_moc_17_gio(client, db):
    co_so, san = _tao_co_so_va_bang_gia(db)
    ngay = _ngay_tuong_lai(db)

    nguoi_dat = db.query(NguoiDung).filter_by(email="schedule-owner@gmail.com").one()
    dat_san = DatSan(
        ma_dat_san="DS-UC06-BOOKED-1",
        id_nguoi_dat=nguoi_dat.id,
        id_san_con=san.id,
        loai_dat=LoaiDatSan.TRUC_TUYEN,
        bat_dau=datetime.combine(ngay, time(18, 0), tzinfo=VIETNAM_TZ),
        ket_thuc=datetime.combine(ngay, time(19, 0), tzinfo=VIETNAM_TZ),
        tong_tien=250_000,
        tien_coc=125_000,
        trang_thai=TrangThaiDatSan.DA_COC,
    )
    db.add(dat_san)
    db.flush()
    db.add_all(
        [
            KhungGioDat(
                id_dat_san=dat_san.id,
                id_san_con=san.id,
                ngay=ngay,
                gio_bat_dau=time(18, 0),
                don_gia=75_000,
                dang_giu=True,
            ),
            KhungGioDat(
                id_dat_san=dat_san.id,
                id_san_con=san.id,
                ngay=ngay,
                gio_bat_dau=time(18, 30),
                don_gia=75_000,
                dang_giu=True,
            ),
        ]
    )
    db.commit()

    response = client.get(f"/api/co-so/{co_so.id}/lich", params={"ngay": ngay.isoformat()})

    assert response.status_code == 200
    schedule = response.json()
    slots = schedule["san_con"][0]["khung_gio"]
    assert len(slots) == 34
    by_time = {slot["gio_bat_dau"]: slot for slot in slots}
    assert by_time["18:00:00"]["trang_thai"] == "DA_DAT"
    assert by_time["18:30:00"]["trang_thai"] == "DA_DAT"
    assert by_time["16:00:00"]["don_gia"] == 50_000
    assert by_time["17:00:00"]["don_gia"] == 75_000
    assert tinh_tong_tien_va_tien_coc(
        [by_time["16:00:00"]["don_gia"]] * 2
        + [by_time["17:00:00"]["don_gia"]] * 2
    ) == (250_000, 125_000)


def test_ngay_le_ngay_thuong_dung_bang_gia_cuoi_tuan(client, db):
    co_so, _ = _tao_co_so_va_bang_gia(db)
    today = datetime.now(timezone.utc).astimezone(VIETNAM_TZ).date()
    ngay_le = next(
        candidate
        for delta in range(1, 31)
        if (candidate := today + timedelta(days=delta)).weekday() < 5
        and db.get(NgayLe, candidate) is None
    )
    db.add(NgayLe(ngay=ngay_le, ten="Ngày lễ kiểm thử"))
    db.commit()

    response = client.get(
        f"/api/co-so/{co_so.id}/lich", params={"ngay": ngay_le.isoformat()}
    )

    assert response.status_code == 200
    schedule = response.json()
    assert schedule["loai_ngay"] == LoaiNgay.CUOI_TUAN.value
    assert schedule["san_con"][0]["khung_gio"][0]["don_gia"] == 60_000


def test_lich_phan_biet_giu_cho_con_han_va_da_het_han(client, db):
    co_so, san = _tao_co_so_va_bang_gia(db)
    ngay = _ngay_tuong_lai(db)
    nguoi_dat = db.query(NguoiDung).filter_by(email="schedule-owner@gmail.com").one()
    now = datetime.now(timezone.utc)
    con_han = DatSan(
        ma_dat_san="DS-UC06-HOLD-1",
        id_nguoi_dat=nguoi_dat.id,
        id_san_con=san.id,
        loai_dat=LoaiDatSan.TRUC_TUYEN,
        bat_dau=datetime.combine(ngay, time(19, 0), tzinfo=VIETNAM_TZ),
        ket_thuc=datetime.combine(ngay, time(19, 30), tzinfo=VIETNAM_TZ),
        tong_tien=50_000,
        tien_coc=25_000,
        trang_thai=TrangThaiDatSan.CHO_THANH_TOAN_COC,
        het_han_giu_cho=now + timedelta(minutes=10),
    )
    het_han = DatSan(
        ma_dat_san="DS-UC06-HOLD-2",
        id_nguoi_dat=nguoi_dat.id,
        id_san_con=san.id,
        loai_dat=LoaiDatSan.TRUC_TUYEN,
        bat_dau=datetime.combine(ngay, time(20, 0), tzinfo=VIETNAM_TZ),
        ket_thuc=datetime.combine(ngay, time(20, 30), tzinfo=VIETNAM_TZ),
        tong_tien=50_000,
        tien_coc=25_000,
        trang_thai=TrangThaiDatSan.CHO_THANH_TOAN_COC,
        het_han_giu_cho=now - timedelta(minutes=1),
    )
    db.add_all([con_han, het_han])
    db.flush()
    db.add_all(
        [
            KhungGioDat(
                id_dat_san=con_han.id,
                id_san_con=san.id,
                ngay=ngay,
                gio_bat_dau=time(19, 0),
                don_gia=50_000,
                dang_giu=True,
            ),
            KhungGioDat(
                id_dat_san=het_han.id,
                id_san_con=san.id,
                ngay=ngay,
                gio_bat_dau=time(20, 0),
                don_gia=50_000,
                dang_giu=True,
            ),
        ]
    )
    db.commit()

    response = client.get(
        f"/api/co-so/{co_so.id}/lich", params={"ngay": ngay.isoformat()}
    )

    assert response.status_code == 200
    slots = {
        slot["gio_bat_dau"]: slot
        for slot in response.json()["san_con"][0]["khung_gio"]
    }
    assert slots["19:00:00"]["trang_thai"] == "DANG_GIU"
    assert slots["20:00:00"]["trang_thai"] == "TRONG"


def test_lich_tu_choi_ngay_ngoai_pham_vi(client):
    today = datetime.now(timezone.utc).astimezone(VIETNAM_TZ).date()

    assert (
        client.get(
            "/api/co-so/1/lich",
            params={"ngay": (today - timedelta(days=1)).isoformat()},
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/api/co-so/1/lich",
            params={"ngay": (today + timedelta(days=31)).isoformat()},
        ).status_code
        == 422
    )
