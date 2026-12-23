"""PostgreSQL enum values shared by the domain modules."""
import enum


class TrangThaiCoSo(str, enum.Enum):
    CHO_DUYET = "CHO_DUYET"
    DANG_HOAT_DONG = "DANG_HOAT_DONG"
    TU_CHOI = "TU_CHOI"
    TAM_NGUNG = "TAM_NGUNG"
    BI_DINH_CHI = "BI_DINH_CHI"


class LoaiSan(str, enum.Enum):
    TIEU_CHUAN = "TIEU_CHUAN"
    VIP = "VIP"


class TrangThaiSanCon(str, enum.Enum):
    HOAT_DONG = "HOAT_DONG"
    BAO_TRI = "BAO_TRI"


class LoaiNgay(str, enum.Enum):
    NGAY_THUONG = "NGAY_THUONG"
    CUOI_TUAN = "CUOI_TUAN"


class LoaiThongBao(str, enum.Enum):
    DAT_SAN = "DAT_SAN"
    THANH_TOAN = "THANH_TOAN"
    HUY = "HUY"
    KEO = "KEO"
    DIEM_UY_TIN = "DIEM_UY_TIN"
    KHIEU_NAI = "KHIEU_NAI"
    HOAN_TIEN = "HOAN_TIEN"
    DUYET_SAN = "DUYET_SAN"
    KHOA_TAI_KHOAN = "KHOA_TAI_KHOAN"


class LoaiDoiTuongThongBao(str, enum.Enum):
    DAT_SAN = "DAT_SAN"
    KEO = "KEO"
    KHIEU_NAI = "KHIEU_NAI"


class LoaiDatSan(str, enum.Enum):
    TRUC_TUYEN = "TRUC_TUYEN"
    TAI_CHO = "TAI_CHO"


class TrangThaiDatSan(str, enum.Enum):
    CHO_THANH_TOAN_COC = "CHO_THANH_TOAN_COC"
    DA_COC = "DA_COC"
    DANG_DIEN_RA = "DANG_DIEN_RA"
    HOAN_THANH = "HOAN_THANH"
    DA_HUY = "DA_HUY"


class TacNhanHuyDatSan(str, enum.Enum):
    NGUOI_CHOI = "NGUOI_CHOI"
    CHU_SAN = "CHU_SAN"
    HE_THONG = "HE_THONG"


class DiemDanh(str, enum.Enum):
    CO_MAT = "CO_MAT"
    DEN_MUON = "DEN_MUON"
    DEN_MUON_QUA_45_PHUT = "DEN_MUON_QUA_45_PHUT"
    VANG_MAT = "VANG_MAT"


class LoaiGiaoDich(str, enum.Enum):
    COC = "COC"
    THU_CON_LAI = "THU_CON_LAI"
    THANH_TOAN_DU = "THANH_TOAN_DU"


class PhuongThucThanhToan(str, enum.Enum):
    VNPAY = "VNPAY"
    VIETQR = "VIETQR"
    TIEN_MAT_TAI_QUAY = "TIEN_MAT_TAI_QUAY"


class TrangThaiGiaoDich(str, enum.Enum):
    CHO = "CHO"
    THANH_CONG = "THANH_CONG"
    THAT_BAI = "THAT_BAI"


class LyDoHoanTien(str, enum.Enum):
    HUY_HOP_LE = "HUY_HOP_LE"
    CHU_SAN_HUY = "CHU_SAN_HUY"
    KEO_BI_HUY = "KEO_BI_HUY"
    KHIEU_NAI = "KHIEU_NAI"


class KenhHoanTien(str, enum.Enum):
    VNPAY = "VNPAY"
    CHUYEN_KHOAN_THU_CONG = "CHUYEN_KHOAN_THU_CONG"


class TrangThaiHoanTien(str, enum.Enum):
    CHO_HOAN_TIEN = "CHO_HOAN_TIEN"
    THANH_CONG = "THANH_CONG"
    THAT_BAI = "THAT_BAI"


class TrangThaiKeo(str, enum.Enum):
    DANG_TUYEN = "DANG_TUYEN"
    DA_DU_NGUOI = "DA_DU_NGUOI"
    DANG_DIEN_RA = "DANG_DIEN_RA"
    HOAN_THANH = "HOAN_THANH"
    DA_HUY = "DA_HUY"


class TacNhanHuyKeo(str, enum.Enum):
    CHU_KEO = "CHU_KEO"
    CHU_SAN = "CHU_SAN"
    HE_THONG = "HE_THONG"


class TrangThaiThanhVienKeo(str, enum.Enum):
    THAM_GIA = "THAM_GIA"
    DA_RUT = "DA_RUT"


class LyDoUyTin(str, enum.Enum):
    HOAN_THANH_TRAN = "HOAN_THANH_TRAN"
    HUY_SAT_GIO = "HUY_SAT_GIO"
    RUT_KEO_SAT_GIO = "RUT_KEO_SAT_GIO"
    DEN_MUON_HOAC_VANG = "DEN_MUON_HOAC_VANG"
    DANH_GIA_TOT = "DANH_GIA_TOT"
    DANH_GIA_THAP = "DANH_GIA_THAP"
    DIEU_CHINH_KHIEU_NAI = "DIEU_CHINH_KHIEU_NAI"


class LoaiKhieuNai(str, enum.Enum):
    HOAN_COC = "HOAN_COC"
    DIEM_UY_TIN = "DIEM_UY_TIN"
    SU_CO_DAT_SAN = "SU_CO_DAT_SAN"
    KHAC = "KHAC"


class TrangThaiKhieuNai(str, enum.Enum):
    CHO_TIEP_NHAN = "CHO_TIEP_NHAN"
    DANG_XU_LY = "DANG_XU_LY"
    DA_GIAI_QUYET = "DA_GIAI_QUYET"
    DA_TU_CHOI = "DA_TU_CHOI"


class LoaiLichSuKhoaTaiKhoan(str, enum.Enum):
    TAM_KHOA = "TAM_KHOA"
    KHOA_VINH_VIEN = "KHOA_VINH_VIEN"
    MO_KHOA = "MO_KHOA"
