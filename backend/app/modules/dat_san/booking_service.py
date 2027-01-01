import secrets
from datetime import datetime, time, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import LoaiDatSan, TrangThaiDatSan, TrangThaiSanCon
from app.core.errors import AppError
from app.modules.dat_san.booking_repository import DatSanBookingRepository
from app.modules.dat_san.booking_schemas import (
    DatSanHoldResponse,
    KhungGioDatResponse,
    TaoDatSanRequest,
)
from app.modules.dat_san.models import DatSan, KhungGioDat
from app.modules.dat_san.schedule_service import (
    VIETNAM_TZ,
    ScheduleService,
    tinh_tong_tien_va_tien_coc,
)
from app.modules.tai_khoan.models import NguoiDung

HOLD_MINUTES = 15


class DatSanBookingService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DatSanBookingRepository(db)
        self.schedule_service = ScheduleService(db)

    def tao_dat_san(
        self, user: NguoiDung, co_so_id: int, data: TaoDatSanRequest
    ) -> DatSanHoldResponse:
        schedule = self.schedule_service.lay_lich(co_so_id, data.ngay)
        san_con = next(
            (san for san in schedule.san_con if san.id == data.id_san_con), None
        )
        if san_con is None:
            raise AppError(404, "KHONG_TIM_THAY_SAN_CON", "Không tìm thấy sân con.")
        if san_con.trang_thai != TrangThaiSanCon.HOAT_DONG:
            raise AppError(409, "SAN_DANG_BAO_TRI", "Sân con hiện không nhận đặt chỗ.")

        khung_gio_map = {khung.gio_bat_dau: khung for khung in san_con.khung_gio}
        selected_slots = [khung_gio_map.get(gio) for gio in data.khung_gio]
        if any(khung is None or khung.don_gia is None for khung in selected_slots):
            raise AppError(
                422,
                "KHUNG_GIO_KHONG_HOP_LE",
                "Một hoặc nhiều khung giờ chưa được cấu hình giá.",
            )
        if any(khung.trang_thai != "TRONG" for khung in selected_slots):
            raise AppError(
                409,
                "TRUNG_LICH",
                "Một hoặc nhiều khung giờ vừa được giữ chỗ hoặc đặt trước.",
            )

        prices = [khung.don_gia for khung in selected_slots if khung is not None]
        tong_tien, tien_coc = tinh_tong_tien_va_tien_coc(prices)
        now = security.now_utc()
        starts = data.khung_gio[0]
        ends = (
            datetime.combine(data.ngay, data.khung_gio[-1])
            + timedelta(minutes=30)
        ).time()
        dat_san = DatSan(
            ma_dat_san=f"DS-{data.ngay:%Y%m%d}-{secrets.token_hex(4).upper()}",
            id_nguoi_dat=user.id,
            id_san_con=san_con.id,
            loai_dat=LoaiDatSan.TRUC_TUYEN,
            bat_dau=datetime.combine(data.ngay, starts, tzinfo=VIETNAM_TZ).astimezone(
                timezone.utc
            ),
            ket_thuc=datetime.combine(data.ngay, ends, tzinfo=VIETNAM_TZ).astimezone(
                timezone.utc
            ),
            tong_tien=tong_tien,
            tien_coc=tien_coc,
            trang_thai=TrangThaiDatSan.CHO_THANH_TOAN_COC,
            ngay_tao=now,
            het_han_giu_cho=now + timedelta(minutes=HOLD_MINUTES),
        )
        try:
            self.repo.them_dat_san(dat_san)
            self.repo.them_khung_gio(
                [
                    KhungGioDat(
                        id_dat_san=dat_san.id,
                        id_san_con=san_con.id,
                        ngay=data.ngay,
                        gio_bat_dau=khung.gio_bat_dau,
                        don_gia=khung.don_gia,
                        dang_giu=True,
                    )
                    for khung in selected_slots
                    if khung is not None and khung.don_gia is not None
                ]
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint_name == "uq_khung_gio_dat_slot_dang_giu":
                raise AppError(
                    409,
                    "TRUNG_LICH",
                    "Khung giờ bạn chọn vừa được người khác giữ chỗ. Vui lòng tải lại lịch.",
                ) from exc
            raise

        self.db.refresh(dat_san)
        khung_gio_response = [
            KhungGioDatResponse.model_validate(khung)
            for khung in self.repo.lay_khung_gio(dat_san.id)
        ]
        return DatSanHoldResponse(
            id=dat_san.id,
            ma_dat_san=dat_san.ma_dat_san,
            id_nguoi_dat=dat_san.id_nguoi_dat,
            id_san_con=dat_san.id_san_con,
            ngay=data.ngay,
            khung_gio=khung_gio_response,
            loai_dat=dat_san.loai_dat,
            bat_dau=dat_san.bat_dau,
            ket_thuc=dat_san.ket_thuc,
            tong_tien=dat_san.tong_tien,
            tien_coc=dat_san.tien_coc,
            trang_thai=dat_san.trang_thai,
            het_han_giu_cho=dat_san.het_han_giu_cho,
            ngay_tao=dat_san.ngay_tao,
        )
