"""Quy tắc nghiệp vụ thuần cho điểm uy tín và đánh giá chéo (BR-28..33, UC-15).

Tách riêng khỏi CSDL để có thể chạy unit test độc lập bằng pytest.
"""
from datetime import datetime, timedelta

from app.core.domain_enums import DiemDanh, LyDoUyTin

DIEM_MIN = 0
DIEM_MAX = 100
DIEM_MAC_DINH = 90
NGUONG_GHEP_KEO = 60
MOC_GIO_HUY_RUT = 8
MOC_GIO_TAO_KEO = 24
HAN_DANH_GIA_GIO = 48

DELTA_MAC_DINH: dict[LyDoUyTin, int] = {
    LyDoUyTin.HOAN_THANH_TRAN: 2,
    LyDoUyTin.HUY_SAT_GIO: -5,
    LyDoUyTin.RUT_KEO_SAT_GIO: -5,
    LyDoUyTin.DEN_MUON_HOAC_VANG: -10,
    LyDoUyTin.DANH_GIA_TOT: 2,
    LyDoUyTin.DANH_GIA_THAP: -2,
}


def tinh_diem_uy_tin_moi(diem_hien_tai: int, thay_doi: int) -> int:
    """Tính điểm uy tín mới, kẹp chặt trong đoạn [0, 100] (BR-28)."""
    if not (DIEM_MIN <= diem_hien_tai <= DIEM_MAX):
        raise ValueError("Điểm uy tín hiện tại phải nằm trong khoảng 0–100.")
    if thay_doi == 0:
        raise ValueError("Mức thay đổi điểm uy tín phải khác 0.")
    return max(DIEM_MIN, min(DIEM_MAX, diem_hien_tai + thay_doi))


def du_dieu_kien_ghep_keo(diem_uy_tin: int) -> bool:
    """Người chơi cần tối thiểu 60 điểm uy tín để tạo/tham gia kèo (BR-29)."""
    return diem_uy_tin >= NGUONG_GHEP_KEO


def can_khoa_tai_khoan(diem_uy_tin: int) -> bool:
    """Điểm uy tín về 0 thì tự động khóa tài khoản (SC-01)."""
    return diem_uy_tin <= DIEM_MIN


def du_thoi_gian_tao_keo(thoi_diem_bat_dau: datetime, hien_tai: datetime) -> bool:
    """Chỉ cho phép tạo kèo trước giờ chơi ít nhất 24 giờ (UC-12)."""
    return (thoi_diem_bat_dau - hien_tai) >= timedelta(hours=MOC_GIO_TAO_KEO)


def la_rut_sat_gio(thoi_diem_bat_dau: datetime, thoi_diem_thao_tac: datetime) -> bool:
    """Trả về True nếu thao tác hủy/rút diễn ra dưới mốc 8 giờ trước giờ bắt đầu."""
    return (thoi_diem_bat_dau - thoi_diem_thao_tac) < timedelta(hours=MOC_GIO_HUY_RUT)


def trong_han_danh_gia(thoi_diem_ket_thuc: datetime, hien_tai: datetime) -> bool:
    """Đánh giá chéo chỉ hợp lệ trong vòng 48 giờ sau khi trận kết thúc (UC-15)."""
    khoang_cach = hien_tai - thoi_diem_ket_thuc
    return timedelta(0) <= khoang_cach <= timedelta(hours=HAN_DANH_GIA_GIO)


def tinh_delta_danh_gia(
    diem_dung_gio: int, diem_thai_do: int, diem_trinh_do: int
) -> tuple[LyDoUyTin, int] | None:
    """Quy đổi điểm đánh giá 3 tiêu chí (1–5) sang biến động uy tín."""
    for diem in (diem_dung_gio, diem_thai_do, diem_trinh_do):
        if not (1 <= diem <= 5):
            raise ValueError("Điểm từng tiêu chí đánh giá phải từ 1 đến 5.")
    trung_binh = (diem_dung_gio + diem_thai_do + diem_trinh_do) / 3
    if trung_binh >= 4.0:
        return (LyDoUyTin.DANH_GIA_TOT, DELTA_MAC_DINH[LyDoUyTin.DANH_GIA_TOT])
    if trung_binh <= 2.0:
        return (LyDoUyTin.DANH_GIA_THAP, DELTA_MAC_DINH[LyDoUyTin.DANH_GIA_THAP])
    return None


def tinh_delta_diem_danh(diem_danh: DiemDanh) -> tuple[LyDoUyTin, int] | None:
    """Trừ 10 điểm uy tín khi đến muộn quá 45 phút hoặc vắng mặt."""
    if diem_danh in (DiemDanh.DEN_MUON_QUA_45_PHUT, DiemDanh.VANG_MAT):
        return (LyDoUyTin.DEN_MUON_HOAC_VANG, DELTA_MAC_DINH[LyDoUyTin.DEN_MUON_HOAC_VANG])
    return None
