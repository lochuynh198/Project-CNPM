from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.domain_enums import TrangThaiSanCon
from app.core.errors import AppError
from app.modules.co_so.models import BangGia
from app.modules.dat_san.expiration import giai_phong_giu_cho_het_han
from app.modules.dat_san.schedule_repository import ScheduleRepository
from app.modules.dat_san.schedule_schemas import (
    KhungGioLichResponse,
    LichTrongResponse,
    SanConLichResponse,
)

VIETNAM_TZ = timezone(timedelta(hours=7))
MAX_ADVANCE_DAYS = 30
SLOT_MINUTES = 30
PRICE_ROUNDING_UNIT = 1_000


def tinh_gia_mot_khung(bang_gia: BangGia) -> int:
    he_so_phan_tram = int(bang_gia.he_so_gia * 100)
    gia_mot_khung = (
        bang_gia.don_gia_co_ban * he_so_phan_tram + 100_000
    ) // 200_000
    gia = gia_mot_khung * PRICE_ROUNDING_UNIT
    if gia <= 0:
        raise AppError(
            409,
            "BANG_GIA_KHONG_HOP_LE",
            "Mức giá hiện tại không tạo ra đơn giá hợp lệ cho khung 30 phút.",
        )
    return gia


def tinh_tong_tien_va_tien_coc(don_gia_cac_khung: list[int]) -> tuple[int, int]:
    if not don_gia_cac_khung or any(gia <= 0 for gia in don_gia_cac_khung):
        raise ValueError("Cần ít nhất một đơn giá khung giờ hợp lệ.")
    tong_tien = sum(don_gia_cac_khung)
    return tong_tien, tong_tien // 2


def _tao_cac_moc_gio(gio_mo: time, gio_dong: time) -> list[time]:
    current = datetime.combine(date.min, gio_mo)
    closing = datetime.combine(date.min, gio_dong)
    result = []
    while current < closing:
        result.append(current.time())
        current += timedelta(minutes=SLOT_MINUTES)
    return result


class ScheduleService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ScheduleRepository(db)

    def lay_lich(self, co_so_id: int, ngay: date) -> LichTrongResponse:
        now = datetime.now(timezone.utc)
        today_vn = now.astimezone(VIETNAM_TZ).date()
        if ngay < today_vn or ngay > today_vn + timedelta(days=MAX_ADVANCE_DAYS):
            raise AppError(
                422,
                "DU_LIEU_KHONG_HOP_LE",
                f"Chỉ hỗ trợ xem lịch từ hôm nay đến {MAX_ADVANCE_DAYS} ngày tiếp theo.",
                {"ngay": "Ngày xem lịch nằm ngoài phạm vi cho phép."},
            )

        giai_phong_giu_cho_het_han(self.db, now)
        co_so = self.repo.lay_co_so_hoat_dong(co_so_id)
        if co_so is None:
            raise AppError(404, "KHONG_TIM_THAY_CO_SO", "Không tìm thấy cơ sở đang hoạt động.")

        loai_ngay = self.repo.lay_loai_ngay(ngay)
        bang_gia = self.repo.lay_bang_gia_hieu_luc(co_so_id, loai_ngay, now)
        san_con = self.repo.lay_san_con(co_so_id)
        trang_thai_khung_gio = self.repo.lay_trang_thai_khung_gio(
            [san.id for san in san_con], ngay, now
        )
        moc_gio = _tao_cac_moc_gio(co_so.gio_mo, co_so.gio_dong)
        now_vn = now.astimezone(VIETNAM_TZ)

        san_con_response = []
        for san in san_con:
            khung_gio_response = []
            for gio_bat_dau in moc_gio:
                start_vn = datetime.combine(ngay, gio_bat_dau, tzinfo=VIETNAM_TZ)
                if start_vn <= now_vn:
                    trang_thai = "DA_QUA"
                elif san.trang_thai != TrangThaiSanCon.HOAT_DONG:
                    trang_thai = "BAO_TRI"
                else:
                    trang_thai = trang_thai_khung_gio.get(
                        (san.id, gio_bat_dau), "TRONG"
                    )

                row = next(
                    (
                        gia
                        for gia in bang_gia
                        if gia.loai_san == san.loai_san
                        and gia.gio_bat_dau <= gio_bat_dau < gia.gio_ket_thuc
                    ),
                    None,
                )
                don_gia = tinh_gia_mot_khung(row) if row is not None else None
                khung_gio_response.append(
                    KhungGioLichResponse(
                        gio_bat_dau=gio_bat_dau,
                        don_gia=don_gia,
                        trang_thai=trang_thai,
                    )
                )
            san_con_response.append(
                SanConLichResponse(
                    id=san.id,
                    ten=san.ten,
                    loai_san=san.loai_san,
                    trang_thai=san.trang_thai,
                    khung_gio=khung_gio_response,
                )
            )

        return LichTrongResponse(
            ngay=ngay,
            loai_ngay=loai_ngay,
            co_bang_gia=bool(bang_gia),
            san_con=san_con_response,
        )
