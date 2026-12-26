"""Nghiệp vụ sàn ghép kèo (UC-12, UC-13, UC-14, BR-29, BR-32, BR-33, BR-36, SC-03)."""
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import (
    KenhHoanTien, LoaiGiaoDich, LyDoHoanTien, LyDoUyTin, TacNhanHuyDatSan,
    TacNhanHuyKeo, TrangThaiDatSan, TrangThaiGiaoDich, TrangThaiHoanTien,
    TrangThaiKeo, TrangThaiThanhVienKeo,
)
from app.core.errors import AppError
from app.modules.dat_san.models import DatSan, GiaoDich, HoanTien, KhungGioDat
from app.modules.keo.models import Keo, ThanhVienKeo
from app.modules.keo.repository import KeoRepository
from app.modules.keo.schemas import (
    KeoChiTietResponse, KeoResponse, RutKeoResponse, TaoKeoRequest,
    ThanhVienKeoItem, XacNhanTiepTucRequest,
)
from app.modules.tai_khoan.models import NguoiDung, TrinhDo
from app.modules.uy_tin import rules as uy_tin_rules
from app.modules.uy_tin.service import UyTinService


class KeoService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = KeoRepository(db)
        self.uy_tin_service = UyTinService(db)

    def _to_response(self, keo: Keo) -> KeoResponse:
        so_nguoi = self.repo.dem_thanh_vien_tham_gia(keo.id)
        return KeoResponse(
            id=keo.id,
            id_dat_san=keo.id_dat_san,
            id_nguoi_tao=keo.id_nguoi_tao,
            ma_trinh_do=keo.ma_trinh_do,
            tom_tat=keo.tom_tat,
            luu_y_tham_gia=keo.luu_y_tham_gia,
            tong_so_nguoi=keo.tong_so_nguoi,
            so_nguoi_hien_tai=so_nguoi,
            chi_phi_du_kien=keo.chi_phi_du_kien,
            trang_thai=keo.trang_thai,
            huy_boi=keo.huy_boi,
            thoi_diem_huy=keo.thoi_diem_huy,
            da_gui_xac_nhan=keo.da_gui_xac_nhan,
            ngay_tao=keo.ngay_tao,
        )

    def _to_detail(self, keo: Keo) -> KeoChiTietResponse:
        base = self._to_response(keo)
        members = [
            ThanhVienKeoItem.model_validate(tv)
            for tv in self.repo.danh_sach_thanh_vien(keo.id)
        ]
        return KeoChiTietResponse(**base.model_dump(), thanh_vien=members)

    def danh_sach_keo(
        self,
        *,
        trang_thai: TrangThaiKeo | None = None,
        ma_trinh_do: int | None = None,
    ) -> list[KeoResponse]:
        ds = self.repo.danh_sach(trang_thai=trang_thai, ma_trinh_do=ma_trinh_do)
        return [self._to_response(k) for k in ds]

    def chi_tiet_keo(self, id_keo: int) -> KeoChiTietResponse:
        keo = self.repo.tim_theo_id(id_keo)
        if keo is None:
            raise AppError(404, "KHONG_TIM_THAY_KEO", "Không tìm thấy kèo ghép trận.")
        return self._to_detail(keo)

    # UC-12: Tạo bài đăng ghép kèo
    def tao_keo(self, user: NguoiDung, data: TaoKeoRequest) -> KeoChiTietResponse:
        if not uy_tin_rules.du_dieu_kien_ghep_keo(user.diem_uy_tin):
            raise AppError(
                403,
                "KHONG_DU_UY_TIN",
                f"Bạn cần tối thiểu {uy_tin_rules.NGUONG_GHEP_KEO} điểm uy tín để tạo kèo.",
            )

        dat_san = self.db.get(DatSan, data.id_dat_san)
        if dat_san is None:
            raise AppError(404, "KHONG_TIM_THAY_DAT_SAN", "Không tìm thấy đơn đặt sân.")
        if dat_san.id_nguoi_dat != user.id:
            raise AppError(
                403, "KHONG_PHAI_CHU_DON", "Chỉ người đặt sân mới được tạo kèo từ đơn này."
            )
        if dat_san.trang_thai != TrangThaiDatSan.DA_COC:
            raise AppError(
                400, "DON_CHUA_COC", "Chỉ có thể tạo kèo từ đơn đặt sân đã đặt cọc."
            )
        now = security.now_utc()
        if dat_san.bat_dau <= now:
            raise AppError(
                400, "QUA_GIO_BAT_DAU", "Không thể tạo kèo cho lượt đặt sân đã qua giờ bắt đầu."
            )
        if not uy_tin_rules.du_thoi_gian_tao_keo(dat_san.bat_dau, now):
            raise AppError(
                400,
                "QUA_SAT_GIO_TAO_KEO",
                f"Chỉ có thể tạo kèo trước giờ chơi ít nhất {uy_tin_rules.MOC_GIO_TAO_KEO} giờ.",
            )
        if self.repo.tim_theo_dat_san(data.id_dat_san) is not None:
            raise AppError(409, "DA_CO_KEO", "Đơn đặt sân này đã được tạo kèo trước đó.")
        if self.db.get(TrinhDo, data.ma_trinh_do) is None:
            raise AppError(422, "TRINH_DO_KHONG_HOP_LE", "Mã trình độ không tồn tại.")

        keo = self.repo.them_keo(
            Keo(
                id_dat_san=data.id_dat_san,
                id_nguoi_tao=user.id,
                ma_trinh_do=data.ma_trinh_do,
                tom_tat=data.tom_tat.strip() if data.tom_tat else None,
                luu_y_tham_gia=data.luu_y_tham_gia.strip() if data.luu_y_tham_gia else None,
                tong_so_nguoi=data.tong_so_nguoi,
                chi_phi_du_kien=data.chi_phi_du_kien,
                trang_thai=TrangThaiKeo.DANG_TUYEN,
            )
        )
        self.db.flush()
        # Tự động thêm chủ kèo vào danh sách thành viên (PA03)
        self.repo.them_thanh_vien(
            ThanhVienKeo(
                id_keo=keo.id,
                id_nguoi_choi=user.id,
                trang_thai=TrangThaiThanhVienKeo.THAM_GIA,
            )
        )
        self.db.commit()
        self.db.refresh(keo)
        return self._to_detail(keo)

    def _kiem_tra_trung_lich(self, user_id: int, dat_san: DatSan, exclude_keo_id: int) -> None:
        """BR-32: Chặn tham gia kèo nếu người chơi đã có đơn đặt sân hoặc kèo khác trùng giờ."""
        # 1. Trùng với đơn đặt sân riêng đang hoạt động
        trung_don = self.db.scalar(
            select(DatSan.id).where(
                DatSan.id_nguoi_dat == user_id,
                DatSan.id != dat_san.id,
                DatSan.trang_thai.in_([
                    TrangThaiDatSan.CHO_THANH_TOAN_COC,
                    TrangThaiDatSan.DA_COC,
                    TrangThaiDatSan.DANG_DIEN_RA,
                ]),
                DatSan.bat_dau < dat_san.ket_thuc,
                DatSan.ket_thuc > dat_san.bat_dau,
            )
        )
        if trung_don is not None:
            raise AppError(409, "TRUNG_LICH", "Bạn đã có đơn đặt sân khác trùng khung giờ này.")

        # 2. Trùng với kèo khác đang tham gia
        trung_keo = self.db.scalar(
            select(Keo.id)
            .join(ThanhVienKeo, ThanhVienKeo.id_keo == Keo.id)
            .join(DatSan, DatSan.id == Keo.id_dat_san)
            .where(
                ThanhVienKeo.id_nguoi_choi == user_id,
                ThanhVienKeo.trang_thai == TrangThaiThanhVienKeo.THAM_GIA,
                Keo.id != exclude_keo_id,
                Keo.trang_thai.in_([
                    TrangThaiKeo.DANG_TUYEN,
                    TrangThaiKeo.DA_DU_NGUOI,
                    TrangThaiKeo.DANG_DIEN_RA,
                ]),
                DatSan.bat_dau < dat_san.ket_thuc,
                DatSan.ket_thuc > dat_san.bat_dau,
            )
        )
        if trung_keo is not None:
            raise AppError(409, "TRUNG_LICH", "Bạn đã tham gia một kèo khác trùng khung giờ này.")

    # UC-13: Tham gia kèo ghép
    def tham_gia_keo(self, user: NguoiDung, id_keo: int) -> KeoChiTietResponse:
        if not uy_tin_rules.du_dieu_kien_ghep_keo(user.diem_uy_tin):
            raise AppError(
                403,
                "KHONG_DU_UY_TIN",
                f"Bạn cần tối thiểu {uy_tin_rules.NGUONG_GHEP_KEO} điểm uy tín để tham gia kèo.",
            )

        keo = self.repo.tim_theo_id_de_cap_nhat(id_keo)
        if keo is None:
            raise AppError(404, "KHONG_TIM_THAY_KEO", "Không tìm thấy kèo ghép trận.")
        if keo.trang_thai != TrangThaiKeo.DANG_TUYEN:
            raise AppError(400, "KEO_KHONG_NHAN_NGUOI", "Kèo hiện không còn nhận thêm người chơi.")

        now = security.now_utc()
        dat_san = self.db.get(DatSan, keo.id_dat_san)
        if dat_san is None or dat_san.bat_dau <= now:
            raise AppError(
                400, "TRAN_DA_BAT_DAU", "Không thể tham gia kèo sau khi trận đấu đã bắt đầu."
            )

        existing = self.repo.lay_thanh_vien(id_keo, user.id)
        if existing is not None and existing.trang_thai == TrangThaiThanhVienKeo.THAM_GIA:
            raise AppError(409, "DA_THAM_GIA", "Bạn đã có mặt trong kèo này.")

        self._kiem_tra_trung_lich(user.id, dat_san, exclude_keo_id=id_keo)

        so_nguoi = self.repo.dem_thanh_vien_tham_gia(id_keo)
        if so_nguoi >= keo.tong_so_nguoi:
            keo.trang_thai = TrangThaiKeo.DA_DU_NGUOI
            self.db.commit()
            raise AppError(409, "KEO_DA_DU_NGUOI", "Kèo đã đủ số lượng người chơi.")

        if existing is not None:
            existing.trang_thai = TrangThaiThanhVienKeo.THAM_GIA
            existing.thoi_diem_tham_gia = now
            existing.thoi_diem_rut = None
            existing.xac_nhan_tiep_tuc = None
        else:
            self.repo.them_thanh_vien(
                ThanhVienKeo(
                    id_keo=id_keo,
                    id_nguoi_choi=user.id,
                    trang_thai=TrangThaiThanhVienKeo.THAM_GIA,
                    thoi_diem_tham_gia=now,
                )
            )
        self.db.flush()

        if self.repo.dem_thanh_vien_tham_gia(id_keo) >= keo.tong_so_nguoi:
            keo.trang_thai = TrangThaiKeo.DA_DU_NGUOI

        self.db.commit()
        self.db.refresh(keo)
        return self._to_detail(keo)

    # UC-14: Rút khỏi kèo (thành viên)
    def rut_keo(self, user: NguoiDung, id_keo: int) -> RutKeoResponse:
        keo = self.repo.tim_theo_id_de_cap_nhat(id_keo)
        if keo is None:
            raise AppError(404, "KHONG_TIM_THAY_KEO", "Không tìm thấy kèo ghép trận.")
        if keo.id_nguoi_tao == user.id:
            raise AppError(
                400,
                "CHU_KEO_KHONG_THE_RUT",
                "Chủ kèo không thể tự rút bằng luồng thành viên; vui lòng hủy kèo hoặc đơn đặt sân.",
            )
        if keo.trang_thai not in (TrangThaiKeo.DANG_TUYEN, TrangThaiKeo.DA_DU_NGUOI):
            raise AppError(400, "KHONG_THE_RUT_KEO", "Không thể rút khỏi kèo ở trạng thái hiện tại.")

        now = security.now_utc()
        dat_san = self.db.get(DatSan, keo.id_dat_san)
        if dat_san is None or dat_san.bat_dau <= now:
            raise AppError(
                400, "TRAN_DA_BAT_DAU", "Không thể rút khỏi kèo sau khi trận đấu đã bắt đầu."
            )

        tv = self.repo.lay_thanh_vien(id_keo, user.id)
        if tv is None or tv.trang_thai != TrangThaiThanhVienKeo.THAM_GIA:
            raise AppError(404, "CHUA_THAM_GIA", "Bạn chưa tham gia kèo này.")

        tv.trang_thai = TrangThaiThanhVienKeo.DA_RUT
        tv.thoi_diem_rut = now

        if keo.trang_thai == TrangThaiKeo.DA_DU_NGUOI:
            keo.trang_thai = TrangThaiKeo.DANG_TUYEN

        bi_tru = False
        if uy_tin_rules.la_rut_sat_gio(dat_san.bat_dau, now):
            delta = uy_tin_rules.DELTA_MAC_DINH[LyDoUyTin.RUT_KEO_SAT_GIO]
            record = self.uy_tin_service.ap_dung_bien_dong(
                user, LyDoUyTin.RUT_KEO_SAT_GIO, delta, id_keo=keo.id
            )
            bi_tru = record is not None

        self.db.commit()
        msg = (
            "Đã rút khỏi kèo (trừ 5 điểm uy tín do rút sát giờ dưới 8 tiếng)."
            if bi_tru
            else "Đã rút khỏi kèo thành công."
        )
        return RutKeoResponse(
            message=msg,
            bi_tru_diem_uy_tin=bi_tru,
            diem_uy_tin_moi=user.diem_uy_tin,
            trang_thai_keo=keo.trang_thai,
        )

    # BR-36 & SC-03: Phản hồi xác nhận tiếp tục ở mốc 2–3 giờ trước trận khi kèo chưa đủ người
    def xac_nhan_tiep_tuc(
        self, user: NguoiDung, id_keo: int, data: XacNhanTiepTucRequest
    ) -> KeoChiTietResponse:
        keo = self.repo.tim_theo_id_de_cap_nhat(id_keo)
        if keo is None:
            raise AppError(404, "KHONG_TIM_THAY_KEO", "Không tìm thấy kèo ghép trận.")
        if keo.trang_thai != TrangThaiKeo.DANG_TUYEN:
            raise AppError(
                400,
                "KHONG_CAN_XAC_NHAN",
                "Chỉ xác nhận tiếp tục khi kèo đang tuyển và chưa đủ người.",
            )

        now = security.now_utc()
        dat_san = self.db.get(DatSan, keo.id_dat_san)
        if dat_san is None or not uy_tin_rules.trong_khung_xac_nhan_tiep_tuc(dat_san.bat_dau, now):
            raise AppError(
                400,
                "NGOAI_KHUNG_XAC_NHAN",
                "Chỉ được xác nhận tiếp tục trong khoảng từ 2 đến 3 giờ trước giờ bắt đầu trận đấu.",
            )

        tv = self.repo.lay_thanh_vien(id_keo, user.id)
        if tv is None or tv.trang_thai != TrangThaiThanhVienKeo.THAM_GIA:
            raise AppError(403, "KHONG_PHAI_THANH_VIEN", "Bạn không phải thành viên của kèo này.")

        tv.xac_nhan_tiep_tuc = data.tiep_tuc
        if not data.tiep_tuc:
            keo.trang_thai = TrangThaiKeo.DA_HUY
            keo.huy_boi = TacNhanHuyKeo.HE_THONG
            keo.thoi_diem_huy = now

            # Hủy đồng bộ đơn đặt sân, giải phóng khung giờ và tạo lệnh hoàn cọc cho chủ kèo
            if dat_san.trang_thai != TrangThaiDatSan.DA_HUY:
                dat_san.trang_thai = TrangThaiDatSan.DA_HUY
                dat_san.huy_boi = TacNhanHuyDatSan.HE_THONG
                dat_san.thoi_diem_huy = now
                self.db.execute(
                    update(KhungGioDat)
                    .where(KhungGioDat.id_dat_san == dat_san.id, KhungGioDat.dang_giu.is_(True))
                    .values(dang_giu=False)
                )
                gd_coc = self.db.scalar(
                    select(GiaoDich).where(
                        GiaoDich.id_dat_san == dat_san.id,
                        GiaoDich.loai == LoaiGiaoDich.COC,
                        GiaoDich.trang_thai == TrangThaiGiaoDich.THANH_CONG,
                    )
                )
                if gd_coc is not None:
                    da_hoan = self.db.scalar(
                        select(HoanTien.id).where(HoanTien.id_giao_dich == gd_coc.id)
                    )
                    if da_hoan is None:
                        self.db.add(
                            HoanTien(
                                id_giao_dich=gd_coc.id,
                                so_tien=gd_coc.so_tien,
                                ly_do=LyDoHoanTien.KEO_BI_HUY,
                                kenh=KenhHoanTien.VNPAY,
                                trang_thai=TrangThaiHoanTien.CHO_HOAN_TIEN,
                            )
                        )

        self.db.commit()
        self.db.refresh(keo)
        return self._to_detail(keo)
