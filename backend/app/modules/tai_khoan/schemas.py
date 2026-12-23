from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator, model_validator

from app.modules.tai_khoan import validators as v
from app.modules.tai_khoan.models import VaiTro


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
