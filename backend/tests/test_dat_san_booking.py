from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from threading import Barrier

from sqlalchemy import select

from app.core.domain_enums import (
    LoaiDatSan,
    LoaiNgay,
    LoaiSan,
    TacNhanHuyDatSan,
    TrangThaiCoSo,
    TrangThaiDatSan,
    TrangThaiSanCon,
)
from app.core.security import create_access_token
from app.modules.co_so.models import BangGia, CoSoSan, NgayLe, SanCon
from app.modules.dat_san.expiration import giai_phong_giu_cho_het_han
from app.modules.dat_san.models import DatSan, KhungGioDat
from app.modules.dat_san.schedule_service import VIETNAM_TZ
from app.modules.tai_khoan.models import NguoiDung, VaiTro


def _ngay_tuong_lai(db) -> date:
    today = datetime.now(timezone.utc).astimezone(VIETNAM_TZ).date()
    return next(
        candidate
        for delta in range(1, 31)
        if (candidate := today + timedelta(days=delta)).weekday() < 5
        and db.get(NgayLe, candidate) is None
    )


def _tao_du_lieu_dat_san(db):
    owner = NguoiDung(
        email="owner-booking@gmail.com",
        ten_hien_thi="OwnerBooking",
        so_dien_thoai="0901234199",
        vai_tro=VaiTro.CHU_SAN,
        mat_khau_hash="x" * 60,
    )
    players = [
        NguoiDung(
            email=f"player-booking-{index}@gmail.com",
            ten_hien_thi=f"PlayerBooking{index}",
            so_dien_thoai=f"09012341{index:02d}",
            vai_tro=VaiTro.NGUOI_CHOI,
            mat_khau_hash="y" * 60,
        )
        for index in (1, 2)
    ]
    db.add_all([owner, *players])
    db.flush()

    co_so = CoSoSan(
        id_chu_san=owner.id,
        ten="Sân UC07",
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
    for loai_ngay in (LoaiNgay.NGAY_THUONG, LoaiNgay.CUOI_TUAN):
        db.add_all(
            [
                BangGia(
                    id_co_so=co_so.id,
                    loai_san=LoaiSan.TIEU_CHUAN,
                    loai_ngay=loai_ngay,
                    gio_bat_dau=time(5, 0),
                    gio_ket_thuc=time(17, 0),
                    don_gia_co_ban=100_000,
                    he_so_gia=Decimal("1.00"),
                    thoi_diem_hieu_luc=now,
                ),
                BangGia(
                    id_co_so=co_so.id,
                    loai_san=LoaiSan.TIEU_CHUAN,
                    loai_ngay=loai_ngay,
                    gio_bat_dau=time(17, 0),
                    gio_ket_thuc=time(22, 0),
                    don_gia_co_ban=100_000,
                    he_so_gia=Decimal("1.50"),
                    thoi_diem_hieu_luc=now,
                ),
            ]
        )
    db.commit()
    return co_so, san, players


def _headers(user: NguoiDung) -> dict[str, str]:
    token = create_access_token(user.id, user.vai_tro.value, user.mat_khau_hash)
    return {"Authorization": f"Bearer {token}"}


def _payload(san_id: int, ngay: date, *gio: str) -> dict:
    return {
        "id_san_con": san_id,
        "ngay": ngay.isoformat(),
        "khung_gio": list(gio),
    }


def test_tao_dat_san_cho_coc_15_phut_va_chup_gia(client, db):
    co_so, san, players = _tao_du_lieu_dat_san(db)
    ngay = _ngay_tuong_lai(db)
    player = players[0]

    response = client.post(
        f"/api/co-so/{co_so.id}/dat-san",
        json=_payload(san.id, ngay, "18:00", "18:30"),
        headers=_headers(player),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["trang_thai"] == TrangThaiDatSan.CHO_THANH_TOAN_COC.value
    assert body["tong_tien"] == 150_000
    assert body["tien_coc"] == 75_000
    assert datetime.fromisoformat(body["bat_dau"].replace("Z", "+00:00")) == datetime.combine(
        ngay, time(18, 0), tzinfo=VIETNAM_TZ
    ).astimezone(timezone.utc)
    assert datetime.fromisoformat(body["ket_thuc"].replace("Z", "+00:00")) == datetime.combine(
        ngay, time(19, 0), tzinfo=VIETNAM_TZ
    ).astimezone(timezone.utc)
    giu_den = datetime.fromisoformat(body["het_han_giu_cho"].replace("Z", "+00:00"))
    ngay_tao = datetime.fromisoformat(body["ngay_tao"].replace("Z", "+00:00"))
    assert timedelta(minutes=14, seconds=59) <= giu_den - ngay_tao <= timedelta(minutes=15)
    assert len(body["khung_gio"]) == 2
    assert all(slot["dang_giu"] for slot in body["khung_gio"])

    saved = db.get(DatSan, body["id"])
    assert saved is not None
    assert saved.id_nguoi_dat == player.id
    assert saved.trang_thai == TrangThaiDatSan.CHO_THANH_TOAN_COC
    assert len(
        list(
            db.scalars(
                select(KhungGioDat).where(KhungGioDat.id_dat_san == saved.id)
            )
        )
    ) == 2


def test_cho_nguoi_khac_dat_cung_khung_gio_dung_mot_lan(client, db):
    co_so, san, players = _tao_du_lieu_dat_san(db)
    ngay = _ngay_tuong_lai(db)
    barrier = Barrier(2)

    def dat_san(player: NguoiDung):
        barrier.wait()
        return client.post(
            f"/api/co-so/{co_so.id}/dat-san",
            json=_payload(san.id, ngay, "18:00", "18:30"),
            headers=_headers(player),
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(dat_san, players))

    assert sorted(response.status_code for response in responses) == [201, 409]
    db.expire_all()
    assert db.scalar(select(DatSan.id)) is not None
    assert len(list(db.scalars(select(DatSan.id)))) == 1


def test_giai_phong_giu_cho_het_han_va_cho_dat_lai(client, db):
    co_so, san, players = _tao_du_lieu_dat_san(db)
    ngay = _ngay_tuong_lai(db)
    now = datetime.now(timezone.utc)
    expired = DatSan(
        ma_dat_san="DS-UC07-EXPIRED-01",
        id_nguoi_dat=players[0].id,
        id_san_con=san.id,
        loai_dat=LoaiDatSan.TRUC_TUYEN,
        bat_dau=datetime.combine(ngay, time(18, 0), tzinfo=VIETNAM_TZ),
        ket_thuc=datetime.combine(ngay, time(18, 30), tzinfo=VIETNAM_TZ),
        tong_tien=50_000,
        tien_coc=25_000,
        trang_thai=TrangThaiDatSan.CHO_THANH_TOAN_COC,
        het_han_giu_cho=now - timedelta(seconds=1),
    )
    db.add(expired)
    db.flush()
    slot = KhungGioDat(
        id_dat_san=expired.id,
        id_san_con=san.id,
        ngay=ngay,
        gio_bat_dau=time(18, 0),
        don_gia=50_000,
        dang_giu=True,
    )
    db.add(slot)
    db.commit()

    assert giai_phong_giu_cho_het_han(db, now) == 1
    db.refresh(expired)
    db.refresh(slot)
    assert expired.trang_thai == TrangThaiDatSan.DA_HUY
    assert expired.huy_boi == TacNhanHuyDatSan.HE_THONG
    assert expired.thoi_diem_huy == now
    assert slot.dang_giu is False

    response = client.post(
        f"/api/co-so/{co_so.id}/dat-san",
        json=_payload(san.id, ngay, "18:00"),
        headers=_headers(players[1]),
    )
    assert response.status_code == 201


def test_dat_san_chi_cho_nguoi_choi_va_tu_choi_gio_khong_kha_dung(client, db):
    co_so, san, players = _tao_du_lieu_dat_san(db)
    ngay = _ngay_tuong_lai(db)
    owner = db.query(NguoiDung).filter_by(email="owner-booking@gmail.com").one()

    forbidden = client.post(
        f"/api/co-so/{co_so.id}/dat-san",
        json=_payload(san.id, ngay, "18:00"),
        headers=_headers(owner),
    )
    invalid = client.post(
        f"/api/co-so/{co_so.id}/dat-san",
        json=_payload(san.id, ngay, "18:00", "18:00"),
        headers=_headers(players[0]),
    )
    nonconsecutive = client.post(
        f"/api/co-so/{co_so.id}/dat-san",
        json=_payload(san.id, ngay, "18:00", "19:00"),
        headers=_headers(players[0]),
    )

    assert forbidden.status_code == 403
    assert invalid.status_code == 422
    assert nonconsecutive.status_code == 422
