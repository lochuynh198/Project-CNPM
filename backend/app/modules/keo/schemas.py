"""Schema Pydantic cho module ghép kèo (UC-12, UC-13, UC-14)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.domain_enums import (
    DiemDanh, TacNhanHuyKeo, TrangThaiKeo, TrangThaiThanhVienKeo,
)


class TaoKeoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_dat_san: int = Field(gt=0)
    ma_trinh_do: int = Field(ge=1, le=14)
    tong_so_nguoi: int = Field(ge=2, le=16)
    chi_phi_du_kien: int | None = Field(default=None, ge=0)
    tom_tat: str | None = Field(default=None, max_length=200)
    luu_y_tham_gia: str | None = None


class HuyKeoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ly_do: str | None = Field(default=None, max_length=500)


class XacNhanTiepTucRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tiep_tuc: bool


class ThanhVienKeoItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_nguoi_choi: int
    ten_hien_thi: str | None = None
    diem_uy_tin: int | None = None
    trang_thai: TrangThaiThanhVienKeo
    xac_nhan_tiep_tuc: bool | None
    diem_danh: DiemDanh | None
    thoi_diem_tham_gia: datetime
    thoi_diem_rut: datetime | None


class KeoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    id_dat_san: int
    id_nguoi_tao: int
    ten_nguoi_tao: str | None = None
    diem_uy_tin_nguoi_tao: int | None = None
    ma_trinh_do: int
    ten_co_so: str | None = None
    dia_chi: str | None = None
    quan_huyen: str | None = None
    ten_san_con: str | None = None
    bat_dau: datetime | None = None
    ket_thuc: datetime | None = None
    tom_tat: str | None
    luu_y_tham_gia: str | None
    tong_so_nguoi: int
    so_nguoi_hien_tai: int
    chi_phi_du_kien: int | None
    trang_thai: TrangThaiKeo
    huy_boi: TacNhanHuyKeo | None
    thoi_diem_huy: datetime | None
    da_gui_xac_nhan: bool
    ngay_tao: datetime


class KeoChiTietResponse(KeoResponse):
    thanh_vien: list[ThanhVienKeoItem]


class RutKeoResponse(BaseModel):
    message: str
    bi_tru_diem_uy_tin: bool
    diem_uy_tin_moi: int
    trang_thai_keo: TrangThaiKeo
