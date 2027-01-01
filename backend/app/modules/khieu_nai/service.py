"""Nghiệp vụ gửi khiếu nại (UC-16) và tiếp nhận/xử lý khiếu nại Admin (UC-28)."""
import secrets
from datetime import timedelta
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import (
    KenhHoanTien, LoaiDoiTuongThongBao, LoaiThongBao, LyDoHoanTien,
    LyDoUyTin, TrangThaiHoanTien, TrangThaiKhieuNai,
)
from app.core.errors import AppError
from app.modules.dat_san.models import DatSan, HoanTien
from app.modules.khieu_nai.models import KhieuNai
from app.modules.khieu_nai.repository import KhieuNaiRepository
from app.modules.khieu_nai.schemas import (
    KhieuNaiResponse, TaoKhieuNaiRequest, XuLyKhieuNaiRequest,
)
from app.modules.tai_khoan.models import NguoiDung
from app.modules.thong_bao.models import ThongBao
from app.modules.uy_tin.service import UyTinService

HAN_KHANG_NGHI = timedelta(days=7)
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB theo UC-16
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
PRIVATE_UPLOAD_DIR = Path(__file__).resolve().parents[3] / "private" / "khieu-nai"


def _detect_image_ext(content: bytes) -> str | None:
    """Kiểm tra magic bytes thực tế của tệp ảnh thay vì chỉ tin content_type."""
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return None


def _sinh_ma_ticket() -> str:
    ngay = security.now_utc().strftime("%Y%m%d")
    hau_to = secrets.token_hex(2).upper()
    return f"KN-{ngay}-{hau_to}"[:16]


class KhieuNaiService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = KhieuNaiRepository(db)
        self.uy_tin_service = UyTinService(db)

    def _to_response(
        self, kn: KhieuNai, *, nguoi_gui: NguoiDung | None = None
    ) -> KhieuNaiResponse:
        anh = self.repo.lay_anh(kn.id)
        if nguoi_gui is None:
            nguoi_gui = self.db.get(NguoiDung, kn.id_nguoi_gui)
        return KhieuNaiResponse(
            id=kn.id,
            ma_ticket=kn.ma_ticket,
            id_nguoi_gui=kn.id_nguoi_gui,
            ten_nguoi_gui=nguoi_gui.ten_hien_thi if nguoi_gui else None,
            email_nguoi_gui=nguoi_gui.email if nguoi_gui else None,
            so_dien_thoai_nguoi_gui=nguoi_gui.so_dien_thoai if nguoi_gui else None,
            id_dat_san=kn.id_dat_san,
            id_admin_xu_ly=kn.id_admin_xu_ly,
            loai=kn.loai,
            so_tien=kn.so_tien,
            ma_giao_dich_vnpay=kn.ma_giao_dich_vnpay,
            tieu_de=kn.tieu_de,
            noi_dung=kn.noi_dung,
            trang_thai=kn.trang_thai,
            phan_hoi=kn.phan_hoi,
            thoi_diem_xu_ly=kn.thoi_diem_xu_ly,
            han_khang_nghi=kn.han_khang_nghi,
            ngay_tao=kn.ngay_tao,
            anh_bang_chung=anh,
        )

    def _to_response_list(self, ds: list[KhieuNai]) -> list[KhieuNaiResponse]:
        if not ds:
            return []
        user_ids = {kn.id_nguoi_gui for kn in ds}
        users = {
            u.id: u for u in self.db.scalars(select(NguoiDung).where(NguoiDung.id.in_(user_ids)))
        }
        return [self._to_response(kn, nguoi_gui=users.get(kn.id_nguoi_gui)) for kn in ds]

    def tai_anh_bang_chung(self, file: UploadFile) -> str:
        content = file.file.read(MAX_IMAGE_BYTES + 1)
        if not content:
            raise AppError(422, "TEP_RONG", "Tệp ảnh không được để trống.")
        if len(content) > MAX_IMAGE_BYTES:
            raise AppError(
                422,
                "TEP_QUA_LON",
                "Kích thước tệp vượt quá 5MB hoặc định dạng không hỗ trợ.",
            )
        ext = _detect_image_ext(content)
        if ext is None or (file.content_type or "").lower() not in ALLOWED_CONTENT_TYPES:
            raise AppError(
                422,
                "DINH_DANG_KHONG_HOP_LE",
                "Kích thước tệp vượt quá 5MB hoặc định dạng không hỗ trợ (chỉ PNG, JPG, WebP).",
            )
        PRIVATE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{security.now_utc().strftime('%Y%m%d%H%M%S')}_{secrets.token_hex(6)}{ext}"
        (PRIVATE_UPLOAD_DIR / filename).write_bytes(content)
        return f"private/khieu-nai/{filename}"

    # UC-16: Người chơi gửi khiếu nại
    def gui_khieu_nai(self, user: NguoiDung, data: TaoKhieuNaiRequest) -> KhieuNaiResponse:
        if len(data.noi_dung) < 20:
            raise AppError(
                422,
                "NOI_DUNG_QUA_NGAN",
                "Nội dung khiếu nại phải có tối thiểu 20 ký tự.",
                {"noi_dung": "Tối thiểu 20 ký tự"},
            )

        if data.id_dat_san is not None:
            dat_san = self.db.get(DatSan, data.id_dat_san)
            if dat_san is None:
                raise AppError(404, "KHONG_TIM_THAY_DAT_SAN", "Không tìm thấy đơn đặt sân.")
            if dat_san.id_nguoi_dat != user.id:
                raise AppError(
                    403, "KHONG_PHAI_CHU_DON", "Bạn chỉ có thể khiếu nại đơn đặt sân của chính mình."
                )

        kn = self.repo.them_khieu_nai(
            KhieuNai(
                ma_ticket=_sinh_ma_ticket(),
                id_nguoi_gui=user.id,
                id_dat_san=data.id_dat_san,
                loai=data.loai,
                so_tien=data.so_tien,
                ma_giao_dich_vnpay=data.ma_giao_dich_vnpay.strip()
                if data.ma_giao_dich_vnpay
                else None,
                tieu_de=data.tieu_de,
                noi_dung=data.noi_dung,
                trang_thai=TrangThaiKhieuNai.CHO_TIEP_NHAN,
            )
        )
        self.db.flush()
        if data.anh_bang_chung:
            self.repo.them_anh(kn.id, data.anh_bang_chung)

        self.repo.them_thong_bao(
            ThongBao(
                id_nguoi_nhan=user.id,
                loai=LoaiThongBao.KHIEU_NAI,
                doi_tuong_loai=LoaiDoiTuongThongBao.KHIEU_NAI,
                id_doi_tuong=kn.id,
                tieu_de=f"Đã tiếp nhận khiếu nại {kn.ma_ticket}",
                noi_dung="Hồ sơ khiếu nại của bạn đã được chuyển tới Quản trị viên để thẩm tra.",
            )
        )
        self.db.commit()
        self.db.refresh(kn)
        return self._to_response(kn)

    def danh_sach_cua_toi(self, user: NguoiDung) -> list[KhieuNaiResponse]:
        return self._to_response_list(self.repo.danh_sach_theo_nguoi_gui(user.id))

    # UC-28: Admin xem Kanban khiếu nại
    def danh_sach_kanban(
        self, trang_thai: TrangThaiKhieuNai | None = None
    ) -> list[KhieuNaiResponse]:
        return self._to_response_list(self.repo.danh_sach_kanban(trang_thai))

    # UC-28: Admin tiếp nhận xử lý
    def tiep_nhan(self, admin: NguoiDung, id_khieu_nai: int) -> KhieuNaiResponse:
        kn = self.repo.tim_theo_id_de_cap_nhat(id_khieu_nai)
        if kn is None:
            raise AppError(404, "KHONG_TIM_THAY_KHIEU_NAI", "Không tìm thấy phiếu khiếu nại.")
        if kn.trang_thai != TrangThaiKhieuNai.CHO_TIEP_NHAN:
            raise AppError(
                409, "TRANG_THAI_KHONG_HOP_LE", "Chỉ tiếp nhận phiếu đang ở trạng thái Chờ tiếp nhận."
            )
        kn.trang_thai = TrangThaiKhieuNai.DANG_XU_LY
        kn.id_admin_xu_ly = admin.id
        self.db.commit()
        self.db.refresh(kn)
        return self._to_response(kn)

    # UC-28: Admin ra phán quyết (Chấp thuận / Bác bỏ)
    def xu_ly(
        self, admin: NguoiDung, id_khieu_nai: int, data: XuLyKhieuNaiRequest
    ) -> KhieuNaiResponse:
        kn = self.repo.tim_theo_id_de_cap_nhat(id_khieu_nai)
        if kn is None:
            raise AppError(404, "KHONG_TIM_THAY_KHIEU_NAI", "Không tìm thấy phiếu khiếu nại.")
        # NFR02: Không cho sửa biên bản khiếu nại sau khi đã đóng
        if kn.trang_thai in (TrangThaiKhieuNai.DA_GIAI_QUYET, TrangThaiKhieuNai.DA_TU_CHOI):
            raise AppError(
                409,
                "KHIEU_NAI_DA_DONG",
                "Phiếu khiếu nại đã được đóng, không thể chỉnh sửa biên bản phân xử.",
            )

        now = security.now_utc()
        kn.id_admin_xu_ly = admin.id
        kn.phan_hoi = data.phan_hoi
        kn.thoi_diem_xu_ly = now

        if data.chap_thuan:
            kn.trang_thai = TrangThaiKhieuNai.DA_GIAI_QUYET
            if data.so_diem_phuc_hoi > 0:
                nguoi_gui = self.db.get(NguoiDung, kn.id_nguoi_gui)
                if nguoi_gui is not None:
                    self.uy_tin_service.ap_dung_bien_dong(
                        nguoi_gui,
                        LyDoUyTin.DIEU_CHINH_KHIEU_NAI,
                        data.so_diem_phuc_hoi,
                        id_khieu_nai=kn.id,
                    )
            if data.tao_lenh_hoan_tien:
                so_tien_hoan = data.so_tien_hoan or kn.so_tien
                if so_tien_hoan <= 0:
                    raise AppError(
                        422, "SO_TIEN_HOAN_KHONG_HOP_LE", "Số tiền hoàn phải lớn hơn 0."
                    )
                muc_toi_da: int | None = kn.so_tien if kn.so_tien > 0 else None
                if kn.id_dat_san is not None:
                    dat_san = self.db.get(DatSan, kn.id_dat_san)
                    if dat_san is not None:
                        muc_toi_da = (
                            min(muc_toi_da, dat_san.tong_tien)
                            if muc_toi_da is not None
                            else dat_san.tong_tien
                        )
                if muc_toi_da is not None and so_tien_hoan > muc_toi_da:
                    raise AppError(
                        422,
                        "SO_TIEN_HOAN_VUOT_MUC",
                        f"Số tiền hoàn không được vượt quá {muc_toi_da} VNĐ.",
                    )
                if not self.repo.da_co_hoan_tien(kn.id):
                    self.repo.them_hoan_tien(
                        HoanTien(
                            id_khieu_nai=kn.id,
                            id_admin_xu_ly=admin.id,
                            so_tien=so_tien_hoan,
                            ly_do=LyDoHoanTien.KHIEU_NAI,
                            kenh=KenhHoanTien.VNPAY,
                            trang_thai=TrangThaiHoanTien.CHO_HOAN_TIEN,
                        )
                    )
            tieu_de_tb = f"Khiếu nại {kn.ma_ticket} đã được giải quyết"
        else:
            kn.trang_thai = TrangThaiKhieuNai.DA_TU_CHOI
            kn.han_khang_nghi = now + HAN_KHANG_NGHI
            tieu_de_tb = f"Khiếu nại {kn.ma_ticket} bị từ chối"

        self.repo.them_thong_bao(
            ThongBao(
                id_nguoi_nhan=kn.id_nguoi_gui,
                loai=LoaiThongBao.KHIEU_NAI,
                doi_tuong_loai=LoaiDoiTuongThongBao.KHIEU_NAI,
                id_doi_tuong=kn.id,
                tieu_de=tieu_de_tb,
                noi_dung=data.phan_hoi,
            )
        )
        self.db.commit()
        self.db.refresh(kn)
        return self._to_response(kn)
