"""Nghiệp vụ sàn ghép kèo (UC-12, UC-13, UC-14, BR-29, BR-32, BR-33, BR-36, SC-03)."""
from datetime import date, time

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import (
    KenhHoanTien, LoaiDoiTuongThongBao, LoaiGiaoDich, LoaiThongBao, LyDoHoanTien,
    LyDoUyTin, TacNhanHuyDatSan, TacNhanHuyKeo, TrangThaiDatSan, TrangThaiGiaoDich,
    TrangThaiHoanTien, TrangThaiKeo, TrangThaiThanhVienKeo,
)
from app.core.errors import AppError
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan, GiaoDich, HoanTien, KhungGioDat
from app.modules.keo.models import Keo, ThanhVienKeo
from app.modules.keo.repository import KeoRepository
from app.modules.keo.schemas import (
    HuyKeoRequest, KeoChiTietResponse, KeoResponse, RutKeoResponse, TaoKeoRequest,
    ThanhVienKeoItem, XacNhanTiepTucRequest,
)
from app.modules.tai_khoan.models import NguoiDung, TrinhDo
from app.modules.thong_bao.models import ThongBao
from app.modules.uy_tin import rules as uy_tin_rules
from app.modules.uy_tin.service import UyTinService


class KeoService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = KeoRepository(db)
        self.uy_tin_service = UyTinService(db)

    def _to_response(
        self,
        keo: Keo,
        *,
        san_info: tuple[DatSan, SanCon, CoSoSan] | None = None,
        nguoi_tao: NguoiDung | None = None,
    ) -> KeoResponse:
        if san_info is None:
            san_info = self.repo.lay_thong_tin_san_cho_keo([keo.id_dat_san]).get(keo.id_dat_san)
        if nguoi_tao is None:
            nguoi_tao = self.db.get(NguoiDung, keo.id_nguoi_tao)

        ds, sc, cs = san_info if san_info is not None else (None, None, None)
        so_nguoi = self.repo.dem_thanh_vien_tham_gia(keo.id)
        return KeoResponse(
            id=keo.id,
            id_dat_san=keo.id_dat_san,
            id_nguoi_tao=keo.id_nguoi_tao,
            ten_nguoi_tao=nguoi_tao.ten_hien_thi if nguoi_tao else None,
            diem_uy_tin_nguoi_tao=nguoi_tao.diem_uy_tin if nguoi_tao else None,
            ma_trinh_do=keo.ma_trinh_do,
            ten_co_so=cs.ten if cs else None,
            dia_chi=cs.dia_chi if cs else None,
            quan_huyen=cs.quan_huyen if cs else None,
            ten_san_con=sc.ten if sc else None,
            bat_dau=ds.bat_dau if ds else None,
            ket_thuc=ds.ket_thuc if ds else None,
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

    def _to_response_list(self, ds_keo: list[Keo]) -> list[KeoResponse]:
        if not ds_keo:
            return []
        san_map = self.repo.lay_thong_tin_san_cho_keo([k.id_dat_san for k in ds_keo])
        user_map = self.repo.lay_nguoi_dung_map([k.id_nguoi_tao for k in ds_keo])
        return [
            self._to_response(
                k,
                san_info=san_map.get(k.id_dat_san),
                nguoi_tao=user_map.get(k.id_nguoi_tao),
            )
            for k in ds_keo
        ]

    def _to_detail(self, keo: Keo) -> KeoChiTietResponse:
        base = self._to_response(keo)
        tv_rows = self.repo.danh_sach_thanh_vien(keo.id)
        user_map = self.repo.lay_nguoi_dung_map([tv.id_nguoi_choi for tv in tv_rows])
        members = [
            ThanhVienKeoItem(
                id_nguoi_choi=tv.id_nguoi_choi,
                ten_hien_thi=user_map[tv.id_nguoi_choi].ten_hien_thi
                if tv.id_nguoi_choi in user_map
                else None,
                diem_uy_tin=user_map[tv.id_nguoi_choi].diem_uy_tin
                if tv.id_nguoi_choi in user_map
                else None,
                trang_thai=tv.trang_thai,
                xac_nhan_tiep_tuc=tv.xac_nhan_tiep_tuc,
                diem_danh=tv.diem_danh,
                thoi_diem_tham_gia=tv.thoi_diem_tham_gia,
                thoi_diem_rut=tv.thoi_diem_rut,
            )
            for tv in tv_rows
        ]
        return KeoChiTietResponse(**base.model_dump(), thanh_vien=members)

    def danh_sach_keo(
        self,
        *,
        trang_thai: TrangThaiKeo | None = None,
        ma_trinh_do: int | None = None,
        quan_huyen: str | None = None,
        ngay: date | None = None,
        gio_tu: time | None = None,
        gio_den: time | None = None,
        chi_phi_toi_da: int | None = None,
    ) -> list[KeoResponse]:
        ds = self.repo.danh_sach(
            trang_thai=trang_thai,
            ma_trinh_do=ma_trinh_do,
            quan_huyen=quan_huyen,
            ngay=ngay,
            gio_tu=gio_tu,
            gio_den=gio_den,
            chi_phi_toi_da=chi_phi_toi_da,
        )
        return self._to_response_list(ds)

    def danh_sach_keo_cua_toi(
        self,
        user: NguoiDung,
        *,
        trang_thai: TrangThaiKeo | None = None,
    ) -> list[KeoResponse]:
        ds = self.repo.danh_sach_da_tham_gia(user.id, trang_thai=trang_thai)
        return self._to_response_list(ds)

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

    # UC-12 (luồng 8a), BR-30, BR-22: Chủ kèo hủy kèo -> hủy đồng bộ đơn đặt sân & xử lý mốc 8 giờ
    def huy_keo(
        self, user: NguoiDung, id_keo: int, data: HuyKeoRequest | None = None
    ) -> KeoChiTietResponse:
        keo = self.repo.tim_theo_id_de_cap_nhat(id_keo)
        if keo is None:
            raise AppError(404, "KHONG_TIM_THAY_KEO", "Không tìm thấy kèo ghép trận.")
        if keo.id_nguoi_tao != user.id:
            raise AppError(403, "KHONG_PHAI_CHU_KEO", "Chỉ chủ kèo mới được hủy kèo này.")
        if keo.trang_thai not in (TrangThaiKeo.DANG_TUYEN, TrangThaiKeo.DA_DU_NGUOI):
            raise AppError(400, "KHONG_THE_HUY_KEO", "Không thể hủy kèo ở trạng thái hiện tại.")

        now = security.now_utc()
        dat_san = self.db.scalar(
            select(DatSan).where(DatSan.id == keo.id_dat_san).with_for_update()
        )
        if dat_san is not None and dat_san.bat_dau <= now:
            raise AppError(
                400, "TRAN_DA_BAT_DAU", "Không thể hủy kèo sau khi trận đấu đã bắt đầu."
            )

        ly_do = data.ly_do.strip() if (data and data.ly_do) else None

        keo.trang_thai = TrangThaiKeo.DA_HUY
        keo.huy_boi = TacNhanHuyKeo.CHU_KEO
        keo.thoi_diem_huy = now

        if dat_san is not None and dat_san.trang_thai != TrangThaiDatSan.DA_HUY:
            trang_thai_don_cu = dat_san.trang_thai
            dat_san.trang_thai = TrangThaiDatSan.DA_HUY
            dat_san.huy_boi = TacNhanHuyDatSan.NGUOI_CHOI
            dat_san.ly_do_huy = ly_do
            dat_san.thoi_diem_huy = now
            self.db.execute(
                update(KhungGioDat)
                .where(KhungGioDat.id_dat_san == dat_san.id, KhungGioDat.dang_giu.is_(True))
                .values(dang_giu=False)
            )
            if trang_thai_don_cu == TrangThaiDatSan.DA_COC:
                if not uy_tin_rules.la_rut_sat_gio(dat_san.bat_dau, now):
                    # Còn >= 8 giờ: hoàn 100% cọc, không trừ điểm uy tín
                    gd_coc = self.db.scalar(
                        select(GiaoDich).where(
                            GiaoDich.id_dat_san == dat_san.id,
                            GiaoDich.loai.in_([LoaiGiaoDich.COC, LoaiGiaoDich.THANH_TOAN_DU]),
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
                                    ly_do=LyDoHoanTien.HUY_HOP_LE,
                                    kenh=KenhHoanTien.VNPAY,
                                    trang_thai=TrangThaiHoanTien.CHO_HOAN_TIEN,
                                )
                            )
                else:
                    # Còn < 8 giờ: mất cọc, trừ chủ kèo 5 điểm uy tín
                    locked_host = (
                        self.db.scalar(
                            select(NguoiDung).where(NguoiDung.id == user.id).with_for_update()
                        )
                        or user
                    )
                    delta = uy_tin_rules.DELTA_MAC_DINH[LyDoUyTin.HUY_SAT_GIO]
                    self.uy_tin_service.ap_dung_bien_dong(
                        locked_host, LyDoUyTin.HUY_SAT_GIO, delta, id_dat_san=dat_san.id
                    )

        noi_dung = (
            f"Chủ kèo {user.ten_hien_thi} đã hủy kèo #{keo.id} và đơn đặt sân liên quan."
            + (f" Lý do: {ly_do}" if ly_do else "")
        )
        for tv in self.repo.danh_sach_thanh_vien(keo.id):
            if tv.trang_thai == TrangThaiThanhVienKeo.THAM_GIA and tv.id_nguoi_choi != user.id:
                self.repo.them_thong_bao(
                    ThongBao(
                        id_nguoi_nhan=tv.id_nguoi_choi,
                        loai=LoaiThongBao.KEO,
                        doi_tuong_loai=LoaiDoiTuongThongBao.KEO,
                        id_doi_tuong=keo.id,
                        tieu_de=f"Kèo #{keo.id} đã bị chủ kèo hủy",
                        noi_dung=noi_dung,
                    )
                )

        self.db.commit()
        self.db.refresh(keo)
        return self._to_detail(keo)

    def _kiem_tra_trung_lich(self, user_id: int, dat_san: DatSan, exclude_keo_id: int) -> None:
        """BR-32: Chặn tham gia kèo nếu người chơi đã có đơn đặt sân hoặc kèo khác trùng giờ."""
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

        so_nguoi_moi = self.repo.dem_thanh_vien_tham_gia(id_keo)
        if so_nguoi_moi >= keo.tong_so_nguoi:
            keo.trang_thai = TrangThaiKeo.DA_DU_NGUOI

        # Thông báo cho chủ kèo khi có người tham gia
        if keo.id_nguoi_tao != user.id:
            self.repo.them_thong_bao(
                ThongBao(
                    id_nguoi_nhan=keo.id_nguoi_tao,
                    loai=LoaiThongBao.KEO,
                    doi_tuong_loai=LoaiDoiTuongThongBao.KEO,
                    id_doi_tuong=keo.id,
                    tieu_de=f"{user.ten_hien_thi} đã tham gia kèo #{keo.id}",
                    noi_dung=(
                        f"Người chơi {user.ten_hien_thi} (uy tín {user.diem_uy_tin}) vừa tham gia kèo. "
                        f"Hiện có {so_nguoi_moi}/{keo.tong_so_nguoi} người."
                    ),
                )
            )
            # UC-13 bước 11: Thông báo xác nhận cho người vừa tham gia kèo
            self.repo.them_thong_bao(
                ThongBao(
                    id_nguoi_nhan=user.id,
                    loai=LoaiThongBao.KEO,
                    doi_tuong_loai=LoaiDoiTuongThongBao.KEO,
                    id_doi_tuong=keo.id,
                    tieu_de=f"Tham gia kèo #{keo.id} thành công",
                    noi_dung=(
                        f"Bạn đã tham gia kèo #{keo.id} ({so_nguoi_moi}/{keo.tong_so_nguoi} người)."
                    ),
                )
            )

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

        # Thông báo cho chủ kèo khi có thành viên rút
        self.repo.them_thong_bao(
            ThongBao(
                id_nguoi_nhan=keo.id_nguoi_tao,
                loai=LoaiThongBao.KEO,
                doi_tuong_loai=LoaiDoiTuongThongBao.KEO,
                id_doi_tuong=keo.id,
                tieu_de=f"{user.ten_hien_thi} đã rút khỏi kèo #{keo.id}",
                noi_dung=f"Thành viên {user.ten_hien_thi} vừa rút khỏi kèo của bạn.",
            )
        )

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
