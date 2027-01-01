"""Schema Pydantic cho module uy_tin và đánh giá chéo (UC-15, UC-16)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.domain_enums import LyDoUyTin


class LichSuUyTinItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    thay_doi: int
    diem_sau: int
    ly_do: LyDoUyTin
    id_dat_san: int | None
    id_keo: int | None
    id_khieu_nai: int | None
    ngay_tao: datetime


class TongQuanUyTinResponse(BaseModel):
    diem_uy_tin: int
    du_dieu_kien_ghep_keo: bool
    nguong_toi_thieu: int
    lich_su: list[LichSuUyTinItem]


class TaoDanhGiaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_nguoi_duoc_danh_gia: int = Field(gt=0)
    diem_dung_gio: int = Field(ge=1, le=5)
    diem_thai_do: int = Field(ge=1, le=5)
    diem_trinh_do: int = Field(ge=1, le=5)
    nhan_xet: str | None = Field(default=None, max_length=500)


class DanhGiaCongKhaiItem(BaseModel):
    """Ẩn danh người đánh giá theo đặc tả PA02/PA03 (không trả id_nguoi_danh_gia)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    id_keo: int
    diem_dung_gio: int
    diem_thai_do: int
    diem_trinh_do: int
    nhan_xet: str | None
    ngay_tao: datetime


class TongHopDanhGiaResponse(BaseModel):
    so_luot: int
    tb_dung_gio: float
    tb_thai_do: float
    tb_trinh_do: float
    danh_sach: list[DanhGiaCongKhaiItem]
