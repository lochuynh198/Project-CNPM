"""Schema Pydantic cho khiếu nại người chơi & xử lý Kanban Admin (UC-16, UC-28)."""
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.domain_enums import LoaiKhieuNai, TrangThaiKhieuNai


class TaoKhieuNaiRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    loai: LoaiKhieuNai
    so_tien: int = Field(default=0, ge=0)
    id_dat_san: int | None = Field(default=None, gt=0)
    ma_giao_dich_vnpay: str | None = Field(default=None, max_length=40)
    tieu_de: str = Field(min_length=3, max_length=200)
    noi_dung: str = Field(min_length=20, max_length=2000)
    anh_bang_chung: list[Annotated[str, Field(min_length=1, max_length=300)]] = Field(
        default_factory=list, max_length=5
    )

    @field_validator("tieu_de", "noi_dung")
    @classmethod
    def strip_required(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Không được để trống nội dung.")
        return cleaned


class XuLyKhieuNaiRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chap_thuan: bool
    phan_hoi: str = Field(min_length=10, max_length=2000)
    so_diem_phuc_hoi: int = Field(default=0, ge=0, le=100)
    tao_lenh_hoan_tien: bool = False
    so_tien_hoan: int | None = Field(default=None, gt=0)

    @field_validator("phan_hoi")
    @classmethod
    def strip_phan_hoi(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 10:
            raise ValueError("Biên bản phân xử phải có tối thiểu 10 ký tự.")
        return cleaned


class UploadAnhResponse(BaseModel):
    duong_dan: str


class KhieuNaiResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ma_ticket: str
    id_nguoi_gui: int
    ten_nguoi_gui: str | None = None
    email_nguoi_gui: str | None = None
    so_dien_thoai_nguoi_gui: str | None = None
    id_dat_san: int | None
    id_admin_xu_ly: int | None
    loai: LoaiKhieuNai
    so_tien: int
    ma_giao_dich_vnpay: str | None
    tieu_de: str
    noi_dung: str
    trang_thai: TrangThaiKhieuNai
    phan_hoi: str | None
    thoi_diem_xu_ly: datetime | None
    han_khang_nghi: datetime | None
    ngay_tao: datetime
    anh_bang_chung: list[str] = Field(default_factory=list)
