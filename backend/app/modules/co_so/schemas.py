from datetime import datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.domain_enums import LoaiNgay, LoaiSan, TrangThaiCoSo, TrangThaiSanCon
from app.modules.tai_khoan.validators import check_phone


class TienIchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ten: str


class AnhCoSoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    duong_dan: str
    thu_tu: int


class SanConResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ten: str
    loai_san: LoaiSan
    mo_ta: str | None = None
    trang_thai: TrangThaiSanCon


class BangGiaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    loai_san: LoaiSan
    loai_ngay: LoaiNgay
    gio_bat_dau: time
    gio_ket_thuc: time
    don_gia_co_ban: int
    he_so_gia: Decimal


class CoSoListItemResponse(BaseModel):
    id: int
    ten: str
    dia_chi: str
    quan_huyen: str
    vi_do: Decimal
    kinh_do: Decimal
    gio_mo: time
    gio_dong: time
    gia_thap_nhat: int | None = None
    gia_cao_nhat: int | None = None
    anh_dai_dien: str | None = None
    tien_ich: list[TienIchResponse] = []


class CoSoListResponse(BaseModel):
    items: list[CoSoListItemResponse]
    total: int
    page: int
    page_size: int


class CoSoDetailResponse(BaseModel):
    id: int
    ten: str
    dia_chi: str
    quan_huyen: str
    vi_do: Decimal
    kinh_do: Decimal
    so_dien_thoai: str | None = None
    mo_ta: str | None = None
    gio_mo: time
    gio_dong: time
    trang_thai: TrangThaiCoSo
    ngay_tao: datetime
    anh: list[AnhCoSoResponse] = []
    tien_ich: list[TienIchResponse] = []
    san_con: list[SanConResponse] = []
    bang_gia: list[BangGiaResponse] = []


class ChuSanCoSoResponse(BaseModel):
    id: int
    id_chu_san: int
    ten_chu_san: str | None = None
    sdt_chu_san: str | None = None
    email_chu_san: str | None = None
    ten: str
    dia_chi: str
    quan_huyen: str
    vi_do: Decimal
    kinh_do: Decimal
    so_dien_thoai: str | None = None
    mo_ta: str | None = None
    gio_mo: time
    gio_dong: time
    duong_dan_gpkd: str
    trang_thai: TrangThaiCoSo
    ly_do_tu_choi: str | None = None
    ngay_duyet: datetime | None = None
    ngay_tao: datetime
    anh: list[AnhCoSoResponse] = []
    tien_ich: list[TienIchResponse] = []
    san_con: list[SanConResponse] = []


def _check_half_hour_time(value: time, field_label: str = "Giờ") -> time:
    if value.tzinfo is not None:
        raise ValueError(f"{field_label} không được chứa múi giờ")
    if value.second != 0 or value.microsecond != 0 or value.minute not in (0, 30):
        raise ValueError(f"{field_label} phải theo bước 30 phút (phút là 00 hoặc 30)")
    return value


class _CoSoThongTinBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ten: str = Field(min_length=1, max_length=150)
    dia_chi: str = Field(min_length=1, max_length=300)
    quan_huyen: str = Field(min_length=1, max_length=100)
    so_dien_thoai: str | None = None
    mo_ta: str | None = None
    gio_mo: time = time(5, 0)
    gio_dong: time = time(22, 0)
    tien_ich_ids: list[int] | None = None
    anh_duong_dan: list[str] | None = None

    @field_validator("ten", "dia_chi", "quan_huyen")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Trường này không được để trống")
        return cleaned

    @field_validator("so_dien_thoai")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return check_phone(value)

    @field_validator("mo_ta")
    @classmethod
    def clean_mo_ta(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("gio_mo", "gio_dong")
    @classmethod
    def validate_time_step(cls, value: time) -> time:
        return _check_half_hour_time(value, "Giờ mở/đóng cửa")

    @field_validator("tien_ich_ids")
    @classmethod
    def validate_tien_ich_ids(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        for tid in value:
            if tid < 1 or tid > 32767:
                raise ValueError("Mã tiện ích không hợp lệ")
        return value

    @field_validator("anh_duong_dan")
    @classmethod
    def validate_anh_duong_dan(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned_list: list[str] = []
        for path in value:
            cleaned = path.strip()
            if not cleaned:
                raise ValueError("Đường dẫn ảnh không được để trống")
            if len(cleaned) > 300:
                raise ValueError("Đường dẫn ảnh tối đa 300 ký tự")
            cleaned_list.append(cleaned)
        return cleaned_list

    @model_validator(mode="after")
    def validate_gio(self):
        if self.gio_mo < time(5, 0) or self.gio_dong > time(22, 0):
            raise ValueError("Hệ thống chỉ cho phép hoạt động trong khung giờ từ 05:00 đến 22:00")
        if self.gio_mo >= self.gio_dong:
            raise ValueError("Giờ đóng cửa phải sau giờ mở cửa")
        return self


class DangKyCoSoRequest(_CoSoThongTinBase):
    vi_do: Decimal = Field(ge=Decimal("-90"), le=Decimal("90"))
    kinh_do: Decimal = Field(ge=Decimal("-180"), le=Decimal("180"))
    duong_dan_gpkd: str = Field(min_length=1, max_length=300)
    so_san_con: int = Field(ge=1, le=100)
    tien_ich_ids: list[int] = []
    anh_duong_dan: list[str] = Field(min_length=1)

    @field_validator("duong_dan_gpkd")
    @classmethod
    def strip_gpkd(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Vui lòng cung cấp đường dẫn Giấy phép kinh doanh")
        return cleaned


class CapNhatCoSoRequest(_CoSoThongTinBase):
    vi_do: Decimal | None = Field(default=None, ge=Decimal("-90"), le=Decimal("90"))
    kinh_do: Decimal | None = Field(default=None, ge=Decimal("-180"), le=Decimal("180"))


class SanConRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ten: str = Field(min_length=1, max_length=50)
    loai_san: LoaiSan = LoaiSan.TIEU_CHUAN
    mo_ta: str | None = Field(default=None, max_length=200)

    @field_validator("ten")
    @classmethod
    def strip_ten(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Vui lòng nhập tên sân con")
        return cleaned

    @field_validator("mo_ta")
    @classmethod
    def strip_mo_ta(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class CapNhatTrangThaiSanConRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trang_thai: TrangThaiSanCon


class AdminCoSoListResponse(BaseModel):
    items: list[ChuSanCoSoResponse]
    total: int
    page: int
    page_size: int


class AdminDuyetCoSoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hanh_dong: Literal["PHE_DUYET", "TU_CHOI", "DINH_CHI", "MO_LAI"]
    ly_do: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_ly_do(self):
        cleaned = self.ly_do.strip() if self.ly_do else None
        self.ly_do = cleaned or None
        if self.hanh_dong in ("TU_CHOI", "DINH_CHI") and not self.ly_do:
            raise ValueError("Vui lòng nhập lý do khi từ chối hoặc đình chỉ cơ sở")
        return self


class BangGiaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    loai_san: LoaiSan
    loai_ngay: LoaiNgay
    gio_bat_dau: time
    gio_ket_thuc: time
    don_gia_co_ban: int = Field(gt=0, le=1_000_000_000)
    he_so_gia: Decimal = Field(default=Decimal("1.00"), gt=Decimal("0"), le=Decimal("99.99"))

    @field_validator("gio_bat_dau", "gio_ket_thuc")
    @classmethod
    def validate_half_hour(cls, value: time) -> time:
        return _check_half_hour_time(value, "Khung giờ bảng giá")

    @field_validator("don_gia_co_ban")
    @classmethod
    def check_boi_so_2000(cls, value: int) -> int:
        if value % 2000 != 0:
            raise ValueError("Đơn giá cơ bản phải là bội số của 2.000đ")
        return value

    @model_validator(mode="after")
    def validate_khung_gio(self):
        if self.gio_bat_dau < time(5, 0) or self.gio_ket_thuc > time(22, 0):
            raise ValueError("Khung giờ bảng giá phải nằm trong khoảng 05:00 đến 22:00")
        if self.gio_bat_dau >= self.gio_ket_thuc:
            raise ValueError("Giờ kết thúc phải sau giờ bắt đầu")
        return self


class UploadResponse(BaseModel):
    duong_dan: str
    ten_tep: str

