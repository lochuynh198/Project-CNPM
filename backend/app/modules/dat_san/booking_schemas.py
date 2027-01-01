from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.domain_enums import LoaiDatSan, TrangThaiDatSan


class TaoDatSanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_san_con: int = Field(gt=0)
    ngay: date
    khung_gio: list[time] = Field(min_length=1, max_length=34)

    @field_validator("khung_gio")
    @classmethod
    def kiem_tra_khung_gio(cls, value: list[time]) -> list[time]:
        if len(set(value)) != len(value):
            raise ValueError("Không được chọn trùng khung giờ.")
        for gio in value:
            if (
                gio.tzinfo is not None
                or gio.second != 0
                or gio.microsecond != 0
                or gio.minute not in (0, 30)
                or gio < time(5, 0)
                or gio > time(21, 30)
            ):
                raise ValueError("Khung giờ phải là block 30 phút trong khoảng 05:00–21:30.")
        sorted_value = sorted(value)
        if any(
            (next_gio.hour * 60 + next_gio.minute) - (gio.hour * 60 + gio.minute) != 30
            for gio, next_gio in zip(sorted_value, sorted_value[1:])
        ):
            raise ValueError("Các khung giờ đã chọn phải liên tiếp nhau.")
        return sorted_value


class KhungGioDatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ngay: date
    gio_bat_dau: time
    don_gia: int
    dang_giu: bool


class DatSanHoldResponse(BaseModel):
    id: int
    ma_dat_san: str
    id_nguoi_dat: int
    id_san_con: int
    ngay: date
    khung_gio: list[KhungGioDatResponse]
    loai_dat: LoaiDatSan
    bat_dau: datetime
    ket_thuc: datetime
    tong_tien: int
    tien_coc: int
    trang_thai: TrangThaiDatSan
    het_han_giu_cho: datetime
    ngay_tao: datetime
