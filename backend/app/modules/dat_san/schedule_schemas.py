from datetime import date, time
from typing import Literal

from pydantic import BaseModel

from app.core.domain_enums import LoaiNgay, LoaiSan, TrangThaiSanCon


TrangThaiKhungGio = Literal["TRONG", "DANG_GIU", "DA_DAT", "DA_QUA", "BAO_TRI"]


class KhungGioLichResponse(BaseModel):
    gio_bat_dau: time
    don_gia: int | None
    trang_thai: TrangThaiKhungGio


class SanConLichResponse(BaseModel):
    id: int
    ten: str
    loai_san: LoaiSan
    trang_thai: TrangThaiSanCon
    khung_gio: list[KhungGioLichResponse]


class LichTrongResponse(BaseModel):
    ngay: date
    loai_ngay: LoaiNgay
    co_bang_gia: bool
    san_con: list[SanConLichResponse]
