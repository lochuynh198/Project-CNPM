"""Unit test thuần cho quy tắc tính điểm uy tín, mốc 8 giờ và hạn đánh giá 48 giờ.

Có thể chạy độc lập không cần PostgreSQL:
    python -m pytest tests/test_uy_tin_rules.py -o addopts="" --noconftest -v
"""
from datetime import datetime, timedelta, timezone

import pytest

from app.core.domain_enums import DiemDanh, LyDoUyTin
from app.modules.uy_tin import rules


@pytest.mark.parametrize(
    "hien_tai,thay_doi,mong_doi",
    [
        (90, 2, 92),
        (99, 2, 100),   # kẹp trần 100
        (100, 5, 100),
        (90, -5, 85),
        (90, -10, 80),
        (5, -10, 0),    # kẹp sàn 0
        (0, -5, 0),
    ],
)
def test_tinh_diem_uy_tin_moi_kep_bien(hien_tai, thay_doi, mong_doi):
    assert rules.tinh_diem_uy_tin_moi(hien_tai, thay_doi) == mong_doi


def test_tinh_diem_uy_tin_moi_loi_dau_vao():
    with pytest.raises(ValueError):
        rules.tinh_diem_uy_tin_moi(90, 0)
    with pytest.raises(ValueError):
        rules.tinh_diem_uy_tin_moi(-1, 2)
    with pytest.raises(ValueError):
        rules.tinh_diem_uy_tin_moi(101, -2)


@pytest.mark.parametrize("diem,hop_le", [(0, False), (59, False), (60, True), (90, True), (100, True)])
def test_du_dieu_kien_ghep_keo(diem, hop_le):
    assert rules.du_dieu_kien_ghep_keo(diem) is hop_le


def test_can_khoa_tai_khoan_khi_ve_0():
    assert rules.can_khoa_tai_khoan(0) is True
    assert rules.can_khoa_tai_khoan(1) is False
    assert rules.can_khoa_tai_khoan(60) is False


def test_du_thoi_gian_tao_keo_24_gio():
    bat_dau = datetime(2026, 12, 26, 18, 0, tzinfo=timezone.utc)
    assert rules.du_thoi_gian_tao_keo(bat_dau, bat_dau - timedelta(hours=24)) is True
    assert rules.du_thoi_gian_tao_keo(bat_dau, bat_dau - timedelta(hours=24, seconds=1)) is True
    assert rules.du_thoi_gian_tao_keo(bat_dau, bat_dau - timedelta(hours=23, minutes=59, seconds=59)) is False


def test_delta_hoan_thanh_tran():
    assert rules.DELTA_MAC_DINH[LyDoUyTin.HOAN_THANH_TRAN] == 2


def test_la_rut_sat_gio_moc_8_tieng():
    bat_dau = datetime(2026, 12, 25, 18, 0, tzinfo=timezone.utc)
    # Đúng 8 tiếng trước -> KHÔNG sát giờ
    assert rules.la_rut_sat_gio(bat_dau, bat_dau - timedelta(hours=8)) is False
    # 8 tiếng 1 giây trước -> KHÔNG sát giờ
    assert rules.la_rut_sat_gio(bat_dau, bat_dau - timedelta(hours=8, seconds=1)) is False
    # 7 tiếng 59 phút 59 giây trước -> SÁT GIỜ (bị trừ 5 điểm)
    assert rules.la_rut_sat_gio(bat_dau, bat_dau - timedelta(hours=7, minutes=59, seconds=59)) is True


def test_trong_han_danh_gia_48_gio():
    ket_thuc = datetime(2026, 12, 25, 20, 0, tzinfo=timezone.utc)
    assert rules.trong_han_danh_gia(ket_thuc, ket_thuc - timedelta(minutes=1)) is False
    assert rules.trong_han_danh_gia(ket_thuc, ket_thuc) is True
    assert rules.trong_han_danh_gia(ket_thuc, ket_thuc + timedelta(hours=48)) is True
    assert rules.trong_han_danh_gia(ket_thuc, ket_thuc + timedelta(hours=48, seconds=1)) is False


def test_trong_khung_xac_nhan_tiep_tuc_2_den_3_gio():
    bat_dau = datetime(2026, 12, 26, 18, 0, tzinfo=timezone.utc)
    assert rules.trong_khung_xac_nhan_tiep_tuc(bat_dau, bat_dau - timedelta(hours=3, seconds=1)) is False
    assert rules.trong_khung_xac_nhan_tiep_tuc(bat_dau, bat_dau - timedelta(hours=3)) is True
    assert rules.trong_khung_xac_nhan_tiep_tuc(bat_dau, bat_dau - timedelta(hours=2, minutes=30)) is True
    assert rules.trong_khung_xac_nhan_tiep_tuc(bat_dau, bat_dau - timedelta(hours=2)) is True
    assert rules.trong_khung_xac_nhan_tiep_tuc(bat_dau, bat_dau - timedelta(hours=1, minutes=59, seconds=59)) is False


def test_tinh_delta_danh_gia_br40():
    # BR-40: TB >= 3.0 -> +2; 2.0 <= TB < 3.0 -> None; TB < 2.0 -> -2
    assert rules.tinh_delta_danh_gia(5, 4, 4) == (LyDoUyTin.DANH_GIA_TOT, 2)
    assert rules.tinh_delta_danh_gia(3, 3, 3) == (LyDoUyTin.DANH_GIA_TOT, 2)
    assert rules.tinh_delta_tu_trung_binh_danh_gia((5 + 5 + 1) / 3) == (LyDoUyTin.DANH_GIA_TOT, 2)
    assert rules.tinh_delta_danh_gia(2, 3, 3) is None   # TB = 2.67
    assert rules.tinh_delta_danh_gia(2, 2, 2) is None   # TB = 2.00
    assert rules.tinh_delta_danh_gia(2, 2, 1) == (LyDoUyTin.DANH_GIA_THAP, -2)  # TB = 1.67
    assert rules.tinh_delta_danh_gia(1, 1, 1) == (LyDoUyTin.DANH_GIA_THAP, -2)
    with pytest.raises(ValueError):
        rules.tinh_delta_danh_gia(0, 3, 3)


def test_tinh_delta_diem_danh():
    assert rules.tinh_delta_diem_danh(DiemDanh.CO_MAT) is None
    assert rules.tinh_delta_diem_danh(DiemDanh.DEN_MUON) is None
    assert rules.tinh_delta_diem_danh(DiemDanh.DEN_MUON_QUA_45_PHUT) == (
        LyDoUyTin.DEN_MUON_HOAC_VANG,
        -10,
    )
    assert rules.tinh_delta_diem_danh(DiemDanh.VANG_MAT) == (
        LyDoUyTin.DEN_MUON_HOAC_VANG,
        -10,
    )
