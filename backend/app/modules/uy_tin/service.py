"""Nghiệp vụ điểm uy tín và đánh giá chéo sau trận (UC-15, UC-16)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import (
    LyDoUyTin, TrangThaiKeo, TrangThaiThanhVienKeo,
)
from app.core.errors import AppError
from app.modules.dat_san.models import DatSan
from app.modules.keo.models import DanhGia, Keo, ThanhVienKeo
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan
from app.modules.uy_tin import rules
from app.modules.uy_tin.models import LichSuUyTin
from app.modules.uy_tin.repository import UyTinRepository
from app.modules.uy_tin.schemas import (
    DanhGiaCongKhaiItem, LichSuUyTinItem, TaoDanhGiaRequest,
    TongHopDanhGiaResponse, TongQuanUyTinResponse,
)


class UyTinService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UyTinRepository(db)

    def ap_dung_bien_dong(
        self,
        nguoi_dung: NguoiDung,
        ly_do: LyDoUyTin,
        thay_doi: int,
        *,
        id_dat_san: int | None = None,
        id_keo: int | None = None,
        id_khieu_nai: int | None = None,
    ) -> LichSuUyTin | None:
        """Cộng/trừ điểm uy tín (idempotent theo từng hành vi, chưa tự commit)."""
        so_nguon = sum(x is not None for x in (id_dat_san, id_keo, id_khieu_nai))
        if so_nguon != 1:
            raise AppError(400, "NGUON_KHONG_HOP_LE", "Mỗi biến động uy tín cần đúng một nguồn.")
        if self.repo.da_co_bien_dong(
            nguoi_dung.id,
            ly_do,
            id_dat_san=id_dat_san,
            id_keo=id_keo,
            id_khieu_nai=id_khieu_nai,
        ):
            return None

        diem_moi = rules.tinh_diem_uy_tin_moi(nguoi_dung.diem_uy_tin, thay_doi)
        nguoi_dung.diem_uy_tin = diem_moi
        if rules.can_khoa_tai_khoan(diem_moi):
            nguoi_dung.trang_thai = TrangThaiTaiKhoan.KHOA_VINH_VIEN
            nguoi_dung.khoa_den = None
        elif (
            ly_do == LyDoUyTin.DIEU_CHINH_KHIEU_NAI
            and thay_doi > 0
            and diem_moi > 0
            and nguoi_dung.trang_thai == TrangThaiTaiKhoan.KHOA_VINH_VIEN
        ):
            # Phục hồi điểm từ khiếu nại lên > 0 thì mở khóa lại tài khoản
            nguoi_dung.trang_thai = TrangThaiTaiKhoan.HOAT_DONG
            nguoi_dung.khoa_den = None
        record = LichSuUyTin(
            id_nguoi_dung=nguoi_dung.id,
            thay_doi=thay_doi,
            diem_sau=diem_moi,
            ly_do=ly_do,
            id_dat_san=id_dat_san,
            id_keo=id_keo,
            id_khieu_nai=id_khieu_nai,
        )
        return self.repo.them_lich_su(record)

    def xem_uy_tin(self, user: NguoiDung) -> TongQuanUyTinResponse:
        lich_su = self.repo.lay_lich_su(user.id)
        return TongQuanUyTinResponse(
            diem_uy_tin=user.diem_uy_tin,
            du_dieu_kien_ghep_keo=rules.du_dieu_kien_ghep_keo(user.diem_uy_tin),
            nguong_toi_thieu=rules.NGUONG_GHEP_KEO,
            lich_su=[LichSuUyTinItem.model_validate(item) for item in lich_su],
        )

    def tao_danh_gia(
        self, user: NguoiDung, id_keo: int, data: TaoDanhGiaRequest
    ) -> DanhGiaCongKhaiItem:
        if data.id_nguoi_duoc_danh_gia == user.id:
            raise AppError(400, "KHONG_TU_DANH_GIA", "Không thể tự đánh giá chính mình.")

        keo = self.db.get(Keo, id_keo)
        if keo is None:
            raise AppError(404, "KHONG_TIM_THAY_KEO", "Không tìm thấy kèo ghép trận.")
        if keo.trang_thai != TrangThaiKeo.HOAN_THANH:
            raise AppError(
                400, "KEO_CHUA_HOAN_THANH", "Chỉ có thể đánh giá sau khi trận đấu hoàn thành."
            )

        dat_san = self.db.get(DatSan, keo.id_dat_san)
        if dat_san is None or not rules.trong_han_danh_gia(dat_san.ket_thuc, security.now_utc()):
            raise AppError(
                400, "QUA_HAN_DANH_GIA", "Đã quá thời hạn 48 giờ đánh giá sau trận đấu."
            )

        thanh_vien = set(
            self.db.scalars(
                select(ThanhVienKeo.id_nguoi_choi).where(
                    ThanhVienKeo.id_keo == id_keo,
                    ThanhVienKeo.trang_thai == TrangThaiThanhVienKeo.THAM_GIA,
                )
            )
        )
        if user.id not in thanh_vien or data.id_nguoi_duoc_danh_gia not in thanh_vien:
            raise AppError(
                403,
                "KHONG_PHAI_THANH_VIEN",
                "Chỉ các thành viên cùng tham gia trận đấu mới được đánh giá nhau.",
            )

        # Khóa dòng người được đánh giá để chống race condition khi nhiều người đánh giá cùng lúc
        nguoi_duoc_dg = self.db.scalar(
            select(NguoiDung)
            .where(NguoiDung.id == data.id_nguoi_duoc_danh_gia)
            .with_for_update()
        )
        if nguoi_duoc_dg is None:
            raise AppError(404, "KHONG_TIM_THAY_NGUOI_DUNG", "Không tìm thấy người được đánh giá.")

        if self.repo.da_danh_gia(id_keo, user.id, data.id_nguoi_duoc_danh_gia):
            raise AppError(409, "DA_DANH_GIA", "Bạn đã đánh giá người chơi này trong trận đấu này.")

        danh_gia = self.repo.them_danh_gia(
            DanhGia(
                id_keo=id_keo,
                id_nguoi_danh_gia=user.id,
                id_nguoi_duoc_danh_gia=data.id_nguoi_duoc_danh_gia,
                diem_dung_gio=data.diem_dung_gio,
                diem_thai_do=data.diem_thai_do,
                diem_trinh_do=data.diem_trinh_do,
                nhan_xet=data.nhan_xet.strip() if data.nhan_xet else None,
            )
        )
        self.db.flush()

        # BR-40: Tính điểm uy tín theo trung bình TẤT CẢ các đánh giá nhận được trong trận
        tat_ca_dg = self.repo.lay_danh_gia_trong_keo(id_keo, data.id_nguoi_duoc_danh_gia)
        tb_tran = sum(
            (d.diem_dung_gio + d.diem_thai_do + d.diem_trinh_do) / 3 for d in tat_ca_dg
        ) / len(tat_ca_dg)
        ket_qua_uy_tin = rules.tinh_delta_tu_trung_binh_danh_gia(tb_tran)
        bien_dong_cu = self.repo.lay_bien_dong_danh_gia_trong_keo(nguoi_duoc_dg.id, id_keo)

        if ket_qua_uy_tin is None:
            if bien_dong_cu is not None:
                # Hoàn lại biến động cũ khi trung bình trận rơi vào vùng [2.0, 3.0)
                nguoi_duoc_dg.diem_uy_tin = max(
                    rules.DIEM_MIN,
                    min(rules.DIEM_MAX, nguoi_duoc_dg.diem_uy_tin - bien_dong_cu.thay_doi),
                )
                self.db.delete(bien_dong_cu)
        else:
            ly_do_moi, delta_moi = ket_qua_uy_tin
            if bien_dong_cu is None:
                self.ap_dung_bien_dong(nguoi_duoc_dg, ly_do_moi, delta_moi, id_keo=id_keo)
            elif bien_dong_cu.ly_do != ly_do_moi:
                # Chuyển trạng thái (ví dụ từ DANH_GIA_THAP -> DANH_GIA_TOT khi thêm phiếu tốt)
                diem_goc = max(
                    rules.DIEM_MIN,
                    min(rules.DIEM_MAX, nguoi_duoc_dg.diem_uy_tin - bien_dong_cu.thay_doi),
                )
                diem_moi = rules.tinh_diem_uy_tin_moi(diem_goc, delta_moi)
                nguoi_duoc_dg.diem_uy_tin = diem_moi
                bien_dong_cu.ly_do = ly_do_moi
                bien_dong_cu.thay_doi = delta_moi
                bien_dong_cu.diem_sau = diem_moi
                if rules.can_khoa_tai_khoan(diem_moi):
                    nguoi_duoc_dg.trang_thai = TrangThaiTaiKhoan.KHOA_VINH_VIEN
                    nguoi_duoc_dg.khoa_den = None

        self.db.commit()
        self.db.refresh(danh_gia)
        return DanhGiaCongKhaiItem.model_validate(danh_gia)

    def xem_danh_gia_nguoi_dung(self, id_nguoi_dung: int) -> TongHopDanhGiaResponse:
        ds = self.repo.lay_danh_gia_nhan_duoc(id_nguoi_dung)
        n = len(ds)
        if n == 0:
            return TongHopDanhGiaResponse(
                so_luot=0, tb_dung_gio=0.0, tb_thai_do=0.0, tb_trinh_do=0.0, danh_sach=[]
            )
        return TongHopDanhGiaResponse(
            so_luot=n,
            tb_dung_gio=round(sum(x.diem_dung_gio for x in ds) / n, 2),
            tb_thai_do=round(sum(x.diem_thai_do for x in ds) / n, 2),
            tb_trinh_do=round(sum(x.diem_trinh_do for x in ds) / n, 2),
            danh_sach=[DanhGiaCongKhaiItem.model_validate(x) for x in ds],
        )
