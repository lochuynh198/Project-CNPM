"""Nghiệp vụ UC-01, UC-02, UC-03."""
import logging
from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.deps import ACCOUNT_LOCKED
from app.core.domain_enums import LoaiLichSuKhoaTaiKhoan, LoaiThongBao
from app.core.errors import AppError
from app.modules.khieu_nai.models import LichSuKhoaTaiKhoan
from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, VaiTro
from app.modules.tai_khoan.repository import TaiKhoanRepository
from app.modules.tai_khoan.schemas import (
    AdminCheTaiTaiKhoanRequest, AdminNguoiDungDetailResponse, AdminNguoiDungItemResponse,
    AdminNguoiDungListResponse, CapNhatHoSoRequest, DangKyRequest, DangNhapRequest,
    DoiMatKhauRequest, HoSoResponse, TokenResponse, TrinhDoResponse,
)
from app.modules.thong_bao.models import ThongBao

logger = logging.getLogger(__name__)

SAI_TOI_DA = 5  # BR-06
THOI_GIAN_KHOA = timedelta(minutes=15)

SAI_THONG_TIN = "Thông tin tài khoản hoặc mật khẩu không chính xác. Vui lòng thử lại."
KHOA_DANG_NHAP = (
    "Tài khoản đã bị tạm khóa đăng nhập trong 15 phút do nhập sai quá nhiều lần. "
    "Vui lòng thử lại sau."
)
LOI_LUU = "Không thể lưu thay đổi do lỗi hệ thống. Dữ liệu cũ được giữ nguyên."
TRUNG = {
    "ten_hien_thi": "Tên đăng nhập đã tồn tại. Vui lòng dùng tên đăng nhập khác",
    "email": "Email này đã được đăng ký tài khoản. Vui lòng dùng email khác hoặc đăng nhập.",
    "so_dien_thoai": (
        "Số điện thoại này đã được đăng ký tài khoản. Vui lòng dùng số khác hoặc đăng nhập."
    ),
}

_HASH_GIA = security.hash_password("khong-ton-tai")  # để email lạ tốn thời gian như email thật


def _loi_trung(fields: list[str]) -> AppError:
    errors = {f: TRUNG[f] for f in fields}
    message = next(iter(errors.values()), "Thông tin đã được đăng ký.")
    return AppError(409, "DA_TON_TAI", message, errors)


def _loi_khoa_dang_nhap(mo_khoa_luc: datetime) -> AppError:
    # FE dùng thời điểm này để hiện đồng hồ đếm ngược
    return AppError(
        423,
        "TAM_KHOA_DANG_NHAP",
        KHOA_DANG_NHAP,
        {"khoa_dang_nhap_den": mo_khoa_luc.isoformat()},
    )


class TaiKhoanService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TaiKhoanRepository(db)

    # UC-01
    def dang_ky(self, data: DangKyRequest) -> None:
        trung = self.repo.truong_bi_trung(
            ten_hien_thi=data.ten_hien_thi, email=data.email, so_dien_thoai=data.so_dien_thoai
        )
        if trung:
            raise _loi_trung(trung)
        self.repo.them(NguoiDung(
            ten_hien_thi=data.ten_hien_thi,
            email=data.email,
            so_dien_thoai=data.so_dien_thoai,
            vai_tro=VaiTro(data.vai_tro),
            mat_khau_hash=security.hash_password(data.mat_khau),
            diem_uy_tin=90,  # BR-01
        ))
        try:
            self.db.commit()
        except IntegrityError:  # hai người đăng ký cùng lúc
            self.db.rollback()
            raise _loi_trung([])

    # UC-02
    def dang_nhap(self, data: DangNhapRequest) -> TokenResponse:
        user = self.repo.tim_theo_email_de_cap_nhat(data.email)
        if user is None:
            security.verify_password(data.mat_khau, _HASH_GIA)
            raise AppError(401, "SAI_THONG_TIN", SAI_THONG_TIN)

        now = security.now_utc()
        if user.khoa_dang_nhap_den is not None:
            if user.khoa_dang_nhap_den > now:
                raise _loi_khoa_dang_nhap(user.khoa_dang_nhap_den)
            user.khoa_dang_nhap_den = None
            user.so_lan_dang_nhap_sai = 0
        if user.bi_khoa(now):  # BR-05
            raise AppError(403, "TAI_KHOAN_BI_KHOA", ACCOUNT_LOCKED)

        if not security.verify_password(data.mat_khau, user.mat_khau_hash):
            user.so_lan_dang_nhap_sai += 1
            khoa = user.so_lan_dang_nhap_sai >= SAI_TOI_DA
            if khoa:
                user.khoa_dang_nhap_den = now + THOI_GIAN_KHOA
            self.db.commit()  # phải lưu bộ đếm trước khi trả lỗi
            if khoa:
                raise _loi_khoa_dang_nhap(user.khoa_dang_nhap_den)
            raise AppError(401, "SAI_THONG_TIN", SAI_THONG_TIN)

        user.so_lan_dang_nhap_sai = 0
        if user.trang_thai == TrangThaiTaiKhoan.TAM_KHOA:  # đã hết hạn khóa
            user.trang_thai = TrangThaiTaiKhoan.HOAT_DONG
            user.khoa_den = None
        token = self._cap_token(user)
        self.db.commit()
        return token

    def _cap_token(self, user: NguoiDung) -> TokenResponse:
        try:
            token = security.create_access_token(user.id, user.vai_tro.value, user.mat_khau_hash)
        except Exception as exc:  # ngoại lệ 7a
            logger.error("Không ký được JWT: %s", type(exc).__name__)
            self.db.rollback()
            raise AppError(503, "LOI_XAC_THUC", "Lỗi dịch vụ xác thực, vui lòng thử lại sau.")
        return TokenResponse(
            access_token=token,
            expires_in=get_settings().jwt_expire_minutes * 60,
            vai_tro=user.vai_tro,
        )

    # UC-03
    def ho_so(self, user: NguoiDung) -> HoSoResponse:
        trinh_do = self.repo.trinh_do(user.ma_trinh_do) if user.ma_trinh_do else None
        return HoSoResponse(
            id=user.id,
            ten_hien_thi=user.ten_hien_thi,
            email=user.email,
            so_dien_thoai=user.so_dien_thoai,
            vai_tro=user.vai_tro,
            diem_uy_tin=user.diem_uy_tin if user.vai_tro == VaiTro.NGUOI_CHOI else None,
            trinh_do=TrinhDoResponse.model_validate(trinh_do) if trinh_do else None,
        )

    def cap_nhat_ho_so(self, user: NguoiDung, data: CapNhatHoSoRequest) -> HoSoResponse:
        sent = data.model_fields_set
        if "ma_trinh_do" in sent and data.ma_trinh_do is not None:
            if user.vai_tro != VaiTro.NGUOI_CHOI:
                msg = "Chỉ người chơi được khai báo trình độ"
                raise AppError(422, "DU_LIEU_KHONG_HOP_LE", msg, {"ma_trinh_do": msg})
            if self.repo.trinh_do(data.ma_trinh_do) is None:  # BR-08
                msg = "Trình độ không thuộc danh mục của hệ thống"
                raise AppError(422, "DU_LIEU_KHONG_HOP_LE", msg, {"ma_trinh_do": msg})
        if "so_dien_thoai" in sent:
            if self.repo.truong_bi_trung(bo_qua_id=user.id, so_dien_thoai=data.so_dien_thoai):
                raise _loi_trung(["so_dien_thoai"])
            user.so_dien_thoai = data.so_dien_thoai
        if "ma_trinh_do" in sent:
            user.ma_trinh_do = data.ma_trinh_do
        user.ngay_cap_nhat = security.now_utc()
        self._luu(conflict_fields=["so_dien_thoai"] if "so_dien_thoai" in sent else None)
        return self.ho_so(user)

    def doi_mat_khau(self, user: NguoiDung, data: DoiMatKhauRequest) -> TokenResponse:
        if not security.verify_password(data.mat_khau_hien_tai, user.mat_khau_hash):
            msg = "Mật khẩu hiện tại không chính xác. Vui lòng kiểm tra lại."
            raise AppError(400, "SAI_MAT_KHAU", msg, {"mat_khau_hien_tai": msg})
        if security.verify_password(data.mat_khau_moi, user.mat_khau_hash):  # BR-09
            msg = "Mật khẩu mới không được trùng mật khẩu cũ"
            raise AppError(400, "TRUNG_MAT_KHAU_CU", msg, {"mat_khau_moi": msg})
        user.mat_khau_hash = security.hash_password(data.mat_khau_moi)
        user.ngay_cap_nhat = security.now_utc()
        self._luu()
        return self._cap_token(user)

    def _luu(self, conflict_fields: list[str] | None = None) -> None:
        try:
            self.db.commit()
        except IntegrityError as exc:  # phải đứng trước SQLAlchemyError (lớp cha)
            self.db.rollback()
            if conflict_fields:  # người khác vừa lấy mất giá trị này
                raise _loi_trung(conflict_fields)
            logger.error("Không lưu được hồ sơ: %s", type(exc).__name__)
            raise AppError(503, "LOI_LUU_DU_LIEU", LOI_LUU)
        except SQLAlchemyError as exc:  # ngoại lệ 5a
            self.db.rollback()
            logger.error("Không lưu được hồ sơ: %s", type(exc).__name__)
            raise AppError(503, "LOI_LUU_DU_LIEU", LOI_LUU)

    def admin_danh_sach_nguoi_dung(
        self,
        *,
        tu_khoa: str | None = None,
        vai_tro: VaiTro | None = None,
        trang_thai: TrangThaiTaiKhoan | None = None,
        uy_tin_duoi_60: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> AdminNguoiDungListResponse:
        users, total = self.repo.admin_danh_sach_nguoi_dung(
            tu_khoa=tu_khoa,
            vai_tro=vai_tro,
            trang_thai=trang_thai,
            uy_tin_duoi_60=uy_tin_duoi_60,
            page=page,
            page_size=page_size,
        )
        items = [
            AdminNguoiDungItemResponse(
                id=u.id,
                ten_hien_thi=u.ten_hien_thi,
                email=u.email,
                so_dien_thoai=u.so_dien_thoai,
                vai_tro=u.vai_tro,
                diem_uy_tin=u.diem_uy_tin if u.vai_tro == VaiTro.NGUOI_CHOI else None,
                trang_thai=u.trang_thai,
                khoa_den=u.khoa_den,
                ngay_tao=u.ngay_tao,
            )
            for u in users
        ]
        return AdminNguoiDungListResponse(items=items, total=total, page=page, page_size=page_size)

    def admin_chi_tiet_nguoi_dung(self, user_id: int) -> AdminNguoiDungDetailResponse:
        target = self.repo.tim_nguoi_dung_theo_id(user_id)
        if target is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy tài khoản người dùng")
        detail = self.repo.lay_chi_tiet_nguoi_dung_admin(target.id)
        return AdminNguoiDungDetailResponse(
            id=target.id,
            ten_hien_thi=target.ten_hien_thi,
            email=target.email,
            so_dien_thoai=target.so_dien_thoai,
            vai_tro=target.vai_tro,
            diem_uy_tin=target.diem_uy_tin if target.vai_tro == VaiTro.NGUOI_CHOI else None,
            trang_thai=target.trang_thai,
            khoa_den=target.khoa_den,
            ngay_tao=target.ngay_tao,
            **detail,
        )

    def admin_che_tai_tai_khoan(
        self, admin_id: int, user_id: int, data: AdminCheTaiTaiKhoanRequest
    ) -> AdminNguoiDungItemResponse:
        target = self.repo.tim_nguoi_dung_theo_id_de_cap_nhat(user_id)
        if target is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy tài khoản người dùng")
        if target.id == admin_id or target.vai_tro == VaiTro.ADMIN:
            raise AppError(400, "KHONG_HOP_LE", "Không thể áp dụng chế tài lên tài khoản Quản trị viên")

        now = security.now_utc()
        dang_bi_khoa = target.bi_khoa(now)
        if data.hanh_dong == "MO_KHOA":
            if not dang_bi_khoa:
                raise AppError(400, "TRANG_THAI_KHONG_HOP_LE", "Tài khoản đang hoạt động, không cần mở khóa")
            bi_khoa_uy_tin = target.vai_tro == VaiTro.NGUOI_CHOI and target.diem_uy_tin <= 0
            target.trang_thai = TrangThaiTaiKhoan.HOAT_DONG
            target.khoa_den = None
            ly_do_ghi = data.ly_do or "Mở khóa tài khoản"
            if bi_khoa_uy_tin:
                target.diem_uy_tin = 1
                ly_do_ghi = f"[Mở khóa có điều kiện: uy tín 0 -> 1] {ly_do_ghi}"[:500]
            loai_lich_su = LoaiLichSuKhoaTaiKhoan.MO_KHOA
            tieu_de = "Tài khoản đã được mở khóa"
            noi_dung = "Tài khoản của bạn đã được mở khóa và có thể đăng nhập lại bình thường."
        else:
            if dang_bi_khoa and target.trang_thai == TrangThaiTaiKhoan.TAM_KHOA and data.hanh_dong == "KHOA_VINH_VIEN":
                raise AppError(
                    400,
                    "TRANG_THAI_KHONG_HOP_LE",
                    "Không thể chuyển trực tiếp từ tạm khóa sang khóa vĩnh viễn. Vui lòng mở khóa trước.",
                )
            if dang_bi_khoa:
                raise AppError(
                    400,
                    "TRANG_THAI_KHONG_HOP_LE",
                    "Chỉ có thể khóa tài khoản đang ở trạng thái hoạt động",
                )
            ly_do_ghi = data.ly_do
            if data.hanh_dong == "TAM_KHOA_7_NGAY":
                target.trang_thai = TrangThaiTaiKhoan.TAM_KHOA
                target.khoa_den = now + timedelta(days=7)
                loai_lich_su = LoaiLichSuKhoaTaiKhoan.TAM_KHOA
                tieu_de = "Tài khoản bị tạm khóa 7 ngày"
                noi_dung = f"Tài khoản của bạn bị tạm khóa 7 ngày. Lý do: {data.ly_do}"
            elif data.hanh_dong == "TAM_KHOA_30_NGAY":
                target.trang_thai = TrangThaiTaiKhoan.TAM_KHOA
                target.khoa_den = now + timedelta(days=30)
                loai_lich_su = LoaiLichSuKhoaTaiKhoan.TAM_KHOA
                tieu_de = "Tài khoản bị tạm khóa 30 ngày"
                noi_dung = f"Tài khoản của bạn bị tạm khóa 30 ngày. Lý do: {data.ly_do}"
            else:  # KHOA_VINH_VIEN
                target.trang_thai = TrangThaiTaiKhoan.KHOA_VINH_VIEN
                target.khoa_den = None
                loai_lich_su = LoaiLichSuKhoaTaiKhoan.KHOA_VINH_VIEN
                tieu_de = "Tài khoản bị khóa vĩnh viễn"
                noi_dung = f"Tài khoản của bạn đã bị khóa vĩnh viễn. Lý do: {data.ly_do}"
            self.repo.huy_tham_gia_keo_chua_dien_ra(target.id, now)

        target.ngay_cap_nhat = now
        self.db.add(
            LichSuKhoaTaiKhoan(
                id_nguoi_dung=target.id,
                id_admin=admin_id,
                loai=loai_lich_su,
                ly_do=ly_do_ghi,
                khoa_den=target.khoa_den,
            )
        )
        self.db.add(
            ThongBao(
                id_nguoi_nhan=target.id,
                loai=LoaiThongBao.KHOA_TAI_KHOAN,
                tieu_de=tieu_de,
                noi_dung=noi_dung,
            )
        )
        self._luu()
        self.db.refresh(target)
        return AdminNguoiDungItemResponse(
            id=target.id,
            ten_hien_thi=target.ten_hien_thi,
            email=target.email,
            so_dien_thoai=target.so_dien_thoai,
            vai_tro=target.vai_tro,
            diem_uy_tin=target.diem_uy_tin if target.vai_tro == VaiTro.NGUOI_CHOI else None,
            trang_thai=target.trang_thai,
            khoa_den=target.khoa_den,
            ngay_tao=target.ngay_tao,
        )