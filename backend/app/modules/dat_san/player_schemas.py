"""Schema Pydantic cho lịch sử đặt sân & hủy đặt sân phía Người chơi (UC-09, UC-10)."""
from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field

from app.core.domain_enums import (
    DiemDanh, KenhHoanTien, LoaiDatSan, LoaiGiaoDich, LyDoHoanTien,
    PhuongThucThanhToan, TacNhanHuyDatSan, TrangThaiDatSan, TrangThaiGiaoDich,
    TrangThaiHoanTien, TrangThaiKeo,
)


class KhungGioDatItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ngay: date
    gio_bat_dau: time
    don_gia: int
    dang_giu: bool


class GiaoDichTomTatItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    loai: LoaiGiaoDich
    phuong_thuc: PhuongThucThanhToan
    so_tien: int
    trang_thai: TrangThaiGiaoDich
    thoi_diem_thanh_toan: datetime | None


class HoanTienTomTatItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    so_tien: int
    ly_do: LyDoHoanTien
    kenh: KenhHoanTien
    trang_thai: TrangThaiHoanTien
    thoi_diem_hoan: datetime | None


class LichSuDatSanItem(BaseModel):
    id: int
    ma_dat_san: str
    id_san_con: int
    ten_san_con: str | None = None
    ten_co_so: str | None = None
    dia_chi: str | None = None
    quan_huyen: str | None = None
    loai_dat: LoaiDatSan
    bat_dau: datetime
    ket_thuc: datetime
    tong_tien: int
    tien_coc: int
    trang_thai: TrangThaiDatSan
    het_han_giu_cho: datetime | None = None
    huy_boi: TacNhanHuyDatSan | None = None
    ly_do_huy: str | None = None
    thoi_diem_huy: datetime | None = None
    diem_danh: DiemDanh | None = None
    id_keo: int | None = None
    trang_thai_keo: TrangThaiKeo | None = None
    ngay_tao: datetime


class LichSuDatSanListResponse(BaseModel):
    items: list[LichSuDatSanItem]
    total: int
    page: int
    page_size: int


class ChiTietDatSanPlayerResponse(LichSuDatSanItem):
    khung_gio: list[KhungGioDatItem] = []
    giao_dich: list[GiaoDichTomTatItem] = []
    hoan_tien: list[HoanTienTomTatItem] = []


class HuyDatSanPlayerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ly_do_huy: str | None = Field(default=None, max_length=500)


class HuyDatSanPlayerResponse(BaseModel):
    message: str
    trang_thai: TrangThaiDatSan
    duoc_hoan_coc: bool
    so_tien_hoan: int
    bi_tru_diem_uy_tin: bool
    diem_uy_tin_moi: int
