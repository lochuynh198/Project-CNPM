"""Nghiệp vụ lịch sử đặt sân (UC-09) và hủy đặt sân phía Người chơi (UC-10)."""
from sqlalchemy.orm import Session

from app.core import security
from app.core.deps import ensure_owner
from app.core.domain_enums import (
    KenhHoanTien, LoaiDoiTuongThongBao, LoaiThongBao, LyDoHoanTien, LyDoUyTin,
    PhuongThucThanhToan, TacNhanHuyDatSan, TacNhanHuyKeo, TrangThaiDatSan,
    TrangThaiHoanTien, TrangThaiKeo, TrangThaiThanhVienKeo,
)
from app.core.errors import AppError
from app.modules.co_so.models import CoSoSan, SanCon
from app.modules.dat_san.models import DatSan, HoanTien
from app.modules.dat_san.player_repository import DatSanPlayerRepository
from app.modules.dat_san.player_schemas import (
    ChiTietDatSanPlayerResponse, GiaoDichTomTatItem, HoanTienTomTatItem,
    HuyDatSanPlayerRequest, HuyDatSanPlayerResponse, KhungGioDatItem,
    LichSuDatSanItem, LichSuDatSanListResponse,
)
from app.modules.keo.models import Keo
from app.modules.tai_khoan.models import NguoiDung
from app.modules.thong_bao.models import ThongBao
from app.modules.uy_tin import rules as uy_tin_rules
from app.modules.uy_tin.service import UyTinService


class DatSanPlayerService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DatSanPlayerRepository(db)
        self.uy_tin_service = UyTinService(db)

    def _build_item(
        self,
        ds: DatSan,
        *,
        san_info: tuple[SanCon, CoSoSan] | None = None,
        keo: Keo | None = None,
    ) -> LichSuDatSanItem:
        sc, cs = san_info if san_info is not None else (None, None)
        return LichSuDatSanItem(
            id=ds.id,
            ma_dat_san=ds.ma_dat_san,
            id_san_con=ds.id_san_con,
            ten_san_con=sc.ten if sc else None,
            ten_co_so=cs.ten if cs else None,
            dia_chi=cs.dia_chi if cs else None,
            quan_huyen=cs.quan_huyen if cs else None,
            loai_dat=ds.loai_dat,
            bat_dau=ds.bat_dau,
            ket_thuc=ds.ket_thuc,
            tong_tien=ds.tong_tien,
            tien_coc=ds.tien_coc,
            trang_thai=ds.trang_thai,
            het_han_giu_cho=ds.het_han_giu_cho,
            huy_boi=ds.huy_boi,
            ly_do_huy=ds.ly_do_huy,
            thoi_diem_huy=ds.thoi_diem_huy,
            diem_danh=ds.diem_danh,
            id_keo=keo.id if keo else None,
            trang_thai_keo=keo.trang_thai if keo else None,
            ngay_tao=ds.ngay_tao,
        )

    # UC-09: Danh sách lịch sử đặt sân của người chơi hiện tại
    def danh_sach_cua_toi(
        self,
        user: NguoiDung,
        *,
        trang_thai: TrangThaiDatSan | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> LichSuDatSanListResponse:
        rows, total = self.repo.danh_sach_cua_toi(
            user.id, trang_thai=trang_thai, page=page, page_size=page_size
        )
        san_map = self.repo.lay_thong_tin_san_map([r.id_san_con for r in rows])
        keo_map = self.repo.lay_keo_map([r.id for r in rows])
        items = [
            self._build_item(r, san_info=san_map.get(r.id_san_con), keo=keo_map.get(r.id))
            for r in rows
        ]
        return LichSuDatSanListResponse(
            items=items, total=total, page=page, page_size=page_size
        )

    # UC-09: Chi tiết 1 đơn đặt sân của chính người chơi
    def chi_tiet_cua_toi(self, user: NguoiDung, id_dat_san: int) -> ChiTietDatSanPlayerResponse:
        ds = self.repo.tim_theo_id(id_dat_san)
        if ds is None:
            raise AppError(404, "KHONG_TIM_THAY_DAT_SAN", "Không tìm thấy đơn đặt sân.")
        if ds.id_nguoi_dat is None:
            raise AppError(403, "KHONG_CO_QUYEN", "Bạn không có quyền xem đơn đặt sân này.")
        ensure_owner(ds.id_nguoi_dat, user)

        san_info = self.repo.lay_thong_tin_san_map([ds.id_san_con]).get(ds.id_san_con)
        keo = self.repo.lay_keo_map([ds.id]).get(ds.id)
        base = self._build_item(ds, san_info=san_info, keo=keo)
        return ChiTietDatSanPlayerResponse(
            **base.model_dump(),
            khung_gio=[KhungGioDatItem.model_validate(x) for x in self.repo.lay_khung_gio(ds.id)],
            giao_dich=[
                GiaoDichTomTatItem.model_validate(x) for x in self.repo.lay_giao_dich(ds.id)
            ],
            hoan_tien=[
                HoanTienTomTatItem.model_validate(x)
                for x in self.repo.lay_hoan_tien_theo_dat_san(ds.id)
            ],
        )

    def huy_don_trong_transaction(
        self,
        user: NguoiDung,
        id_dat_san: int,
        *,
        ly_do_huy: str | None = None,
        keo_da_khoa: Keo | None = None,
    ) -> HuyDatSanPlayerResponse:
        """Hàm dùng chung cho UC-10 (hủy đơn) và UC-12 8a (chủ kèo hủy kèo) — không tự commit.

        Thứ tự khóa thống nhất: Keo -> DatSan -> NguoiDung để tránh deadlock với xac_nhan_tiep_tuc.
        """
        keo = (
            keo_da_khoa
            if keo_da_khoa is not None
            else self.repo.tim_keo_theo_dat_san_de_cap_nhat(id_dat_san)
        )
        ds = self.repo.tim_theo_id_de_cap_nhat(id_dat_san)
        if ds is None:
            raise AppError(404, "KHONG_TIM_THAY_DAT_SAN", "Không tìm thấy đơn đặt sân.")
        if ds.id_nguoi_dat is None:
            raise AppError(403, "KHONG_CO_QUYEN", "Bạn không có quyền hủy đơn đặt sân này.")
        ensure_owner(ds.id_nguoi_dat, user)

        if ds.trang_thai not in (TrangThaiDatSan.CHO_THANH_TOAN_COC, TrangThaiDatSan.DA_COC):
            raise AppError(
                400,
                "TRANG_THAI_KHONG_THE_HUY",
                "Chỉ có thể hủy đơn đang chờ cọc hoặc đã đặt cọc.",
            )

        now = security.now_utc()
        if ds.bat_dau <= now:
            raise AppError(
                400,
                "QUA_GIO_BAT_DAU",
                "Không thể hủy đơn đặt sân sau khi ca chơi đã bắt đầu.",
            )

        trang_thai_cu = ds.trang_thai
        ly_do = (ly_do_huy.strip() or None) if ly_do_huy else None
        truoc_8_gio = not uy_tin_rules.la_rut_sat_gio(ds.bat_dau, now)

        # Kiểm tra giao dịch cọc trước khi đổi trạng thái đơn (tránh hủy đơn khi thiếu giao dịch cọc)
        gd_coc = None
        if trang_thai_cu == TrangThaiDatSan.DA_COC and truoc_8_gio:
            gd_coc = self.repo.lay_giao_dich_coc_thanh_cong(ds.id)
            if gd_coc is None:
                raise AppError(
                    409,
                    "THIEU_GIAO_DICH_COC",
                    "Không tìm thấy giao dịch cọc hợp lệ của đơn đặt sân để tạo lệnh hoàn tiền.",
                )

        ds.trang_thai = TrangThaiDatSan.DA_HUY
        ds.huy_boi = TacNhanHuyDatSan.NGUOI_CHOI
        ds.ly_do_huy = ly_do
        ds.thoi_diem_huy = now
        self.repo.giai_phong_khung_gio(ds.id)

        # Nếu đơn có kèo ghép đang mở -> hủy đồng bộ kèo và báo các thành viên
        if keo is not None and keo.trang_thai in (
            TrangThaiKeo.DANG_TUYEN,
            TrangThaiKeo.DA_DU_NGUOI,
        ):
            keo.trang_thai = TrangThaiKeo.DA_HUY
            keo.huy_boi = TacNhanHuyKeo.CHU_KEO
            keo.thoi_diem_huy = now
            for tv in self.repo.lay_thanh_vien_keo(keo.id):
                if (
                    tv.trang_thai == TrangThaiThanhVienKeo.THAM_GIA
                    and tv.id_nguoi_choi != user.id
                ):
                    self.repo.them_thong_bao(
                        ThongBao(
                            id_nguoi_nhan=tv.id_nguoi_choi,
                            loai=LoaiThongBao.KEO,
                            doi_tuong_loai=LoaiDoiTuongThongBao.KEO,
                            id_doi_tuong=keo.id,
                            tieu_de=f"Kèo #{keo.id} đã bị hủy do chủ kèo hủy sân",
                            noi_dung=f"Đơn đặt sân {ds.ma_dat_san} đã bị hủy nên kèo ghép trận bị hủy theo.",
                        )
                    )

        duoc_hoan_coc = False
        so_tien_hoan = 0
        bi_tru_uy_tin = False

        locked_user = self.repo.tim_nguoi_dung_de_cap_nhat(user.id) or user

        if trang_thai_cu == TrangThaiDatSan.DA_COC:
            if truoc_8_gio:
                duoc_hoan_coc = True
                so_tien_hoan = gd_coc.so_tien
                if not self.repo.da_co_hoan_tien_giao_dich(gd_coc.id):
                    kenh_hoan = (
                        KenhHoanTien.CHUYEN_KHOAN_THU_CONG
                        if gd_coc.phuong_thuc == PhuongThucThanhToan.TIEN_MAT_TAI_QUAY
                        else KenhHoanTien.VNPAY
                    )
                    self.repo.them_hoan_tien(
                        HoanTien(
                            id_giao_dich=gd_coc.id,
                            so_tien=gd_coc.so_tien,
                            ly_do=LyDoHoanTien.HUY_HOP_LE,
                            kenh=kenh_hoan,
                            trang_thai=TrangThaiHoanTien.CHO_HOAN_TIEN,
                        )
                    )
            else:
                # Hủy dưới mốc 8 giờ: mất cọc + trừ 5 điểm uy tín qua UyTinService
                delta = uy_tin_rules.DELTA_MAC_DINH[LyDoUyTin.HUY_SAT_GIO]
                record = self.uy_tin_service.ap_dung_bien_dong(
                    locked_user, LyDoUyTin.HUY_SAT_GIO, delta, id_dat_san=ds.id
                )
                bi_tru_uy_tin = record is not None

        if trang_thai_cu == TrangThaiDatSan.CHO_THANH_TOAN_COC:
            msg = "Đã hủy đơn giữ chỗ thành công."
        elif duoc_hoan_coc:
            msg = f"Đã hủy đơn đặt sân thành công. Yêu cầu hoàn 100% tiền cọc ({so_tien_hoan:,}đ) đã được tạo."
        else:
            msg = "Đã hủy đơn đặt sân sát giờ (dưới 8 tiếng): không hoàn tiền cọc và trừ 5 điểm uy tín."

        self.repo.them_thong_bao(
            ThongBao(
                id_nguoi_nhan=locked_user.id,
                loai=LoaiThongBao.HUY,
                doi_tuong_loai=LoaiDoiTuongThongBao.DAT_SAN,
                id_doi_tuong=ds.id,
                tieu_de=f"Đã hủy đơn đặt sân {ds.ma_dat_san}",
                noi_dung=msg,
            )
        )
        return HuyDatSanPlayerResponse(
            message=msg,
            trang_thai=ds.trang_thai,
            duoc_hoan_coc=duoc_hoan_coc,
            so_tien_hoan=so_tien_hoan,
            bi_tru_diem_uy_tin=bi_tru_uy_tin,
            diem_uy_tin_moi=locked_user.diem_uy_tin,
        )

    # UC-10: Hủy đặt sân phía Người chơi (quy tắc mốc 8 giờ)
    def huy_dat_san(
        self,
        user: NguoiDung,
        id_dat_san: int,
        data: HuyDatSanPlayerRequest | None = None,
    ) -> HuyDatSanPlayerResponse:
        res = self.huy_don_trong_transaction(
            user, id_dat_san, ly_do_huy=data.ly_do_huy if data else None
        )
        self.db.commit()
        return res
