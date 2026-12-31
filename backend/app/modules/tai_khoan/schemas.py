from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.domain_enums import LoaiLichSuKhoaTaiKhoan, LyDoUyTin, TrangThaiDatSan, TrangThaiKeo
from app.modules.tai_khoan import validators as v
from app.modules.tai_khoan.models import TrangThaiTaiKhoan, VaiTro


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")  # chặn gửi kèm diem_uy_tin... (BR-10)


class DangKyRequest(Request):
    ten_hien_thi: str
    email: EmailStr
    so_dien_thoai: str
    vai_tro: Literal["NGUOI_CHOI", "CHU_SAN"]  # BR-04: không đăng ký Admin
    mat_khau: str
    xac_nhan_mat_khau: str

    _ten = field_validator("ten_hien_thi")(v.check_display_name)
    _email = field_validator("email")(v.check_gmail)
    _sdt = field_validator("so_dien_thoai")(v.check_phone)
    _mk = field_validator("mat_khau")(v.check_password)

    @field_validator("xac_nhan_mat_khau")
    @classmethod
    def khop(cls, value, info):
        if "mat_khau" in info.data and value != info.data["mat_khau"]:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return value


class DangNhapRequest(Request):
    email: str
    mat_khau: str

    @field_validator("email")
    @classmethod
    def chuan_hoa(cls, value: str) -> str:
        return value.strip().lower()


class CapNhatHoSoRequest(Request):
    so_dien_thoai: str | None = None
    ma_trinh_do: int | None = None

    _sdt = field_validator("so_dien_thoai")(v.check_phone)

    @model_validator(mode="after")
    def co_thay_doi(self):
        if not self.model_fields_set:
            raise ValueError("Chưa có thông tin nào để cập nhật")
        return self


class DoiMatKhauRequest(Request):
    mat_khau_hien_tai: str
    mat_khau_moi: str
    xac_nhan_mat_khau_moi: str

    _mk = field_validator("mat_khau_moi")(v.check_password)

    @field_validator("xac_nhan_mat_khau_moi")
    @classmethod
    def khop(cls, value, info):
        if "mat_khau_moi" in info.data and value != info.data["mat_khau_moi"]:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return value


class TrinhDoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ma: int
    ten: str


class HoSoResponse(BaseModel):
    id: int
    ten_hien_thi: str
    email: str
    so_dien_thoai: str
    vai_tro: VaiTro
    diem_uy_tin: int | None  # chỉ người chơi
    trinh_do: TrinhDoResponse | None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    vai_tro: VaiTro


class MessageResponse(BaseModel):
    message: str


class CapNhatHoSoResponse(MessageResponse):
    ho_so: HoSoResponse


class DoiMatKhauResponse(MessageResponse, TokenResponse):
    pass


class AdminNguoiDungItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ten_hien_thi: str
    email: str
    so_dien_thoai: str
    vai_tro: VaiTro
    diem_uy_tin: int | None = None
    trang_thai: TrangThaiTaiKhoan
    khoa_den: datetime | None = None
    ngay_tao: datetime


class AdminNguoiDungListResponse(BaseModel):
    items: list[AdminNguoiDungItemResponse]
    total: int
    page: int
    page_size: int


class LichSuUyTinItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    thay_doi: int
    diem_sau: int
    ly_do: LyDoUyTin
    id_dat_san: int | None = None
    id_keo: int | None = None
    id_khieu_nai: int | None = None
    ngay_tao: datetime


class LichSuDatSanItemResponse(BaseModel):
    id: int
    ma_dat_san: str
    mo_ta: str
    trang_thai: TrangThaiDatSan
    ngay_tao: datetime


class LichSuKeoItemResponse(BaseModel):
    id: int
    mo_ta: str
    trang_thai: TrangThaiKeo
    ngay_tao: datetime


class LichSuKhoaItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    loai: LoaiLichSuKhoaTaiKhoan
    ly_do: str
    khoa_den: datetime | None = None
    ngay_tao: datetime


class AdminNguoiDungDetailResponse(AdminNguoiDungItemResponse):
    so_lan_bi_khieu_nai: int = 0
    lich_su_uy_tin: list[LichSuUyTinItemResponse] = []
    lich_su_dat_san: list[LichSuDatSanItemResponse] = []
    lich_su_keo: list[LichSuKeoItemResponse] = []
    lich_su_khoa: list[LichSuKhoaItemResponse] = []


class AdminCheTaiTaiKhoanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hanh_dong: Literal["TAM_KHOA_7_NGAY", "TAM_KHOA_30_NGAY", "KHOA_VINH_VIEN", "MO_KHOA"]
    ly_do: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_ly_do(self):
        cleaned = self.ly_do.strip() if self.ly_do else None
        self.ly_do = cleaned or None
        if self.hanh_dong != "MO_KHOA" and not self.ly_do:
            raise ValueError("Vui lòng nhập lý do áp dụng chế tài")
        return self
