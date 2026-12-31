from datetime import datetime, time, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import ensure_owner
from app.core.domain_enums import LoaiThongBao, TrangThaiCoSo, TrangThaiSanCon
from app.core.errors import AppError
from app.modules.co_so.models import BangGia, CoSoSan
from app.modules.co_so.repository import CoSoRepository
from app.modules.co_so.schemas import (
    AdminCoSoListResponse,
    AdminDuyetCoSoRequest,
    BangGiaRequest,
    BangGiaResponse,
    CapNhatCoSoRequest,
    ChuSanCoSoResponse,
    CoSoDetailResponse,
    CoSoListItemResponse,
    CoSoListResponse,
    DangKyCoSoRequest,
    SanConRequest,
)
from app.modules.tai_khoan.models import NguoiDung
from app.modules.thong_bao.models import ThongBao


class CoSoService:
    def __init__(self, db: Session):
        self.repo = CoSoRepository(db)

    def tim_kiem_co_so(
        self,
        *,
        tu_khoa: str | None = None,
        quan_huyen: str | None = None,
        gia_tu: int | None = None,
        gia_den: int | None = None,
        khung_gio: time | None = None,
        tien_ich_ids: list[int] | None = None,
        vi_do: float | None = None,
        kinh_do: float | None = None,
        page: int = 1,
        page_size: int = 12,
    ) -> CoSoListResponse:
        if khung_gio is not None and khung_gio.tzinfo is not None:
            raise AppError(
                422,
                "DU_LIEU_KHONG_HOP_LE",
                "Khung giờ không được chứa múi giờ",
                {"khung_gio": "Khung giờ không được chứa múi giờ"},
            )
        if gia_tu is not None and gia_den is not None and gia_tu > gia_den:
            raise AppError(
                422,
                "DU_LIEU_KHONG_HOP_LE",
                "Giá tối thiểu không được lớn hơn giá tối đa",
                {"gia_tu": "Giá tối thiểu không được lớn hơn giá tối đa"},
            )

        co_so_list, total = self.repo.tim_kiem_co_so(
            tu_khoa=tu_khoa,
            quan_huyen=quan_huyen,
            gia_tu=gia_tu,
            gia_den=gia_den,
            khung_gio=khung_gio,
            tien_ich_ids=tien_ich_ids,
            vi_do=vi_do,
            kinh_do=kinh_do,
            page=page,
            page_size=page_size,
        )
        co_so_ids = [cs.id for cs in co_so_list]
        anh_map = self.repo.lay_anh_theo_co_so(co_so_ids)
        tien_ich_map = self.repo.lay_tien_ich_theo_co_so(co_so_ids)
        bang_gia_map = self.repo.lay_bang_gia_hieu_luc(co_so_ids)

        items: list[CoSoListItemResponse] = []
        for cs in co_so_list:
            gia_list = [
                round(bg.don_gia_co_ban * bg.he_so_gia) for bg in bang_gia_map.get(cs.id, [])
            ]
            anh_list = anh_map.get(cs.id, [])
            items.append(
                CoSoListItemResponse(
                    id=cs.id,
                    ten=cs.ten,
                    dia_chi=cs.dia_chi,
                    quan_huyen=cs.quan_huyen,
                    vi_do=cs.vi_do,
                    kinh_do=cs.kinh_do,
                    gio_mo=cs.gio_mo,
                    gio_dong=cs.gio_dong,
                    gia_thap_nhat=min(gia_list) if gia_list else None,
                    gia_cao_nhat=max(gia_list) if gia_list else None,
                    anh_dai_dien=anh_list[0].duong_dan if anh_list else None,
                    tien_ich=tien_ich_map.get(cs.id, []),
                )
            )

        return CoSoListResponse(items=items, total=total, page=page, page_size=page_size)

    def chi_tiet_co_so(self, co_so_id: int) -> CoSoDetailResponse:
        cs = self.repo.lay_co_so_hoat_dong(co_so_id)
        if cs is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy cụm sân")

        anh = self.repo.lay_anh_theo_co_so([cs.id]).get(cs.id, [])
        tien_ich = self.repo.lay_tien_ich_theo_co_so([cs.id]).get(cs.id, [])
        san_con = self.repo.lay_san_con_theo_co_so(cs.id)
        bang_gia = self.repo.lay_bang_gia_hieu_luc([cs.id]).get(cs.id, [])

        return CoSoDetailResponse(
            id=cs.id,
            ten=cs.ten,
            dia_chi=cs.dia_chi,
            quan_huyen=cs.quan_huyen,
            vi_do=cs.vi_do,
            kinh_do=cs.kinh_do,
            so_dien_thoai=cs.so_dien_thoai,
            mo_ta=cs.mo_ta,
            gio_mo=cs.gio_mo,
            gio_dong=cs.gio_dong,
            trang_thai=cs.trang_thai,
            ngay_tao=cs.ngay_tao,
            anh=anh,
            tien_ich=tien_ich,
            san_con=san_con,
            bang_gia=bang_gia,
        )

    def _build_chu_san_response(self, cs: CoSoSan) -> ChuSanCoSoResponse:
        anh = self.repo.lay_anh_theo_co_so([cs.id]).get(cs.id, [])
        tien_ich = self.repo.lay_tien_ich_theo_co_so([cs.id]).get(cs.id, [])
        san_con = self.repo.lay_san_con_theo_co_so(cs.id)
        chu_san = self.repo.lay_chu_san_theo_ids([cs.id_chu_san]).get(cs.id_chu_san)
        return ChuSanCoSoResponse(
            id=cs.id,
            id_chu_san=cs.id_chu_san,
            ten_chu_san=chu_san.ten_hien_thi if chu_san else None,
            sdt_chu_san=chu_san.so_dien_thoai if chu_san else None,
            email_chu_san=chu_san.email if chu_san else None,
            ten=cs.ten,
            dia_chi=cs.dia_chi,
            quan_huyen=cs.quan_huyen,
            vi_do=cs.vi_do,
            kinh_do=cs.kinh_do,
            so_dien_thoai=cs.so_dien_thoai,
            mo_ta=cs.mo_ta,
            gio_mo=cs.gio_mo,
            gio_dong=cs.gio_dong,
            duong_dan_gpkd=cs.duong_dan_gpkd,
            trang_thai=cs.trang_thai,
            ly_do_tu_choi=cs.ly_do_tu_choi,
            ngay_duyet=cs.ngay_duyet,
            ngay_tao=cs.ngay_tao,
            anh=anh,
            tien_ich=tien_ich,
            san_con=san_con,
        )

    def _validate_tien_ich(self, tien_ich_ids: list[int]) -> None:
        unique_ids = list(dict.fromkeys(tien_ich_ids))
        if unique_ids and self.repo.dem_tien_ich_hop_le(unique_ids) != len(unique_ids):
            raise AppError(
                422,
                "DU_LIEU_KHONG_HOP_LE",
                "Có tiện ích không tồn tại trong hệ thống",
                {"tien_ich_ids": "Có tiện ích không tồn tại trong hệ thống"},
            )

    def _lay_co_so_chu_san_hoat_dong(self, user: NguoiDung, co_so_id: int) -> CoSoSan:
        cs = self.repo.lay_co_so_theo_id(co_so_id)
        if cs is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy cơ sở sân")
        ensure_owner(cs.id_chu_san, user)
        if cs.trang_thai != TrangThaiCoSo.DANG_HOAT_DONG:
            raise AppError(
                400,
                "TRANG_THAI_KHONG_HOP_LE",
                "Chỉ chỉnh sửa được cơ sở đã được duyệt và đang hoạt động",
            )
        return cs

    def danh_sach_co_so_cua_toi(self, chu_san_id: int) -> list[ChuSanCoSoResponse]:
        co_so_list = self.repo.danh_sach_co_so_cua_chu_san(chu_san_id)
        if not co_so_list:
            return []
        ids = [cs.id for cs in co_so_list]
        anh_map = self.repo.lay_anh_theo_co_so(ids)
        tien_ich_map = self.repo.lay_tien_ich_theo_co_so(ids)
        san_con_map = self.repo.lay_san_con_theo_co_so_map(ids)
        return [
            ChuSanCoSoResponse(
                id=cs.id,
                id_chu_san=cs.id_chu_san,
                ten=cs.ten,
                dia_chi=cs.dia_chi,
                quan_huyen=cs.quan_huyen,
                vi_do=cs.vi_do,
                kinh_do=cs.kinh_do,
                so_dien_thoai=cs.so_dien_thoai,
                mo_ta=cs.mo_ta,
                gio_mo=cs.gio_mo,
                gio_dong=cs.gio_dong,
                duong_dan_gpkd=cs.duong_dan_gpkd,
                trang_thai=cs.trang_thai,
                ly_do_tu_choi=cs.ly_do_tu_choi,
                ngay_duyet=cs.ngay_duyet,
                ngay_tao=cs.ngay_tao,
                anh=anh_map.get(cs.id, []),
                tien_ich=tien_ich_map.get(cs.id, []),
                san_con=san_con_map.get(cs.id, []),
            )
            for cs in co_so_list
        ]

    def dang_ky_co_so(self, chu_san_id: int, data: DangKyCoSoRequest) -> ChuSanCoSoResponse:
        self._validate_tien_ich(data.tien_ich_ids)
        co_so = self.repo.tao_co_so(
            chu_san_id=chu_san_id,
            ten=data.ten,
            dia_chi=data.dia_chi,
            quan_huyen=data.quan_huyen,
            vi_do=data.vi_do,
            kinh_do=data.kinh_do,
            so_dien_thoai=data.so_dien_thoai,
            mo_ta=data.mo_ta,
            gio_mo=data.gio_mo,
            gio_dong=data.gio_dong,
            duong_dan_gpkd=data.duong_dan_gpkd,
            so_san_con=data.so_san_con,
            tien_ich_ids=data.tien_ich_ids,
            anh_duong_dan=data.anh_duong_dan,
        )
        self.repo.db.commit()
        self.repo.db.refresh(co_so)
        return self._build_chu_san_response(co_so)

    def cap_nhat_co_so(
        self, user: NguoiDung, co_so_id: int, data: CapNhatCoSoRequest
    ) -> ChuSanCoSoResponse:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        if data.tien_ich_ids is not None:
            self._validate_tien_ich(data.tien_ich_ids)

        cs.ten = data.ten
        cs.dia_chi = data.dia_chi
        cs.quan_huyen = data.quan_huyen
        cs.so_dien_thoai = data.so_dien_thoai
        cs.mo_ta = data.mo_ta
        cs.gio_mo = data.gio_mo
        cs.gio_dong = data.gio_dong
        if data.vi_do is not None:
            cs.vi_do = data.vi_do
        if data.kinh_do is not None:
            cs.kinh_do = data.kinh_do
        if data.tien_ich_ids is not None:
            self.repo.thay_the_tien_ich(cs.id, data.tien_ich_ids)
        if data.anh_duong_dan is not None:
            self.repo.thay_the_anh(cs.id, data.anh_duong_dan)
        self.repo.db.commit()
        self.repo.db.refresh(cs)
        return self._build_chu_san_response(cs)

    def danh_sach_bang_gia(self, user: NguoiDung, co_so_id: int) -> list[BangGiaResponse]:
        cs = self.repo.lay_co_so_theo_id(co_so_id)
        if cs is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy cơ sở sân")
        ensure_owner(cs.id_chu_san, user)
        return self.repo.lay_bang_gia_hieu_luc([cs.id]).get(cs.id, [])

    def _validate_khung_gio_co_so(self, cs: CoSoSan, data: BangGiaRequest) -> None:
        if data.gio_bat_dau < cs.gio_mo or data.gio_ket_thuc > cs.gio_dong:
            raise AppError(
                422,
                "DU_LIEU_KHONG_HOP_LE",
                "Khung giờ bảng giá phải nằm trong giờ mở/đóng cửa của cơ sở",
                {"gio_bat_dau": "Khung giờ bảng giá phải nằm trong giờ mở/đóng cửa của cơ sở"},
            )

    def them_bang_gia(
        self, user: NguoiDung, co_so_id: int, data: BangGiaRequest
    ) -> BangGiaResponse:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        self._validate_khung_gio_co_so(cs, data)
        if self.repo.kiem_tra_chong_khung_gia(
            co_so_id=cs.id,
            loai_san=data.loai_san,
            loai_ngay=data.loai_ngay,
            gio_bat_dau=data.gio_bat_dau,
            gio_ket_thuc=data.gio_ket_thuc,
        ):
            raise AppError(
                409,
                "CHONG_KHUNG_GIO_GIA",
                "Khung giờ bảng giá bị trùng hoặc giao với khung giờ đã cấu hình",
            )
        bg = BangGia(
            id_co_so=cs.id,
            loai_san=data.loai_san,
            loai_ngay=data.loai_ngay,
            gio_bat_dau=data.gio_bat_dau,
            gio_ket_thuc=data.gio_ket_thuc,
            don_gia_co_ban=data.don_gia_co_ban,
            he_so_gia=data.he_so_gia,
        )
        self.repo.db.add(bg)
        try:
            self.repo.db.commit()
        except IntegrityError:
            self.repo.db.rollback()
            raise AppError(
                409,
                "CHONG_KHUNG_GIO_GIA",
                "Khung giờ bảng giá bị trùng hoặc giao với khung giờ đã cấu hình",
            )
        self.repo.db.refresh(bg)
        return bg

    def cap_nhat_bang_gia(
        self, user: NguoiDung, co_so_id: int, bang_gia_id: int, data: BangGiaRequest
    ) -> BangGiaResponse:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        self._validate_khung_gio_co_so(cs, data)
        bg = self.repo.lay_bang_gia_theo_id(cs.id, bang_gia_id)
        if bg is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy cấu hình bảng giá")
        if self.repo.kiem_tra_chong_khung_gia(
            co_so_id=cs.id,
            loai_san=data.loai_san,
            loai_ngay=data.loai_ngay,
            gio_bat_dau=data.gio_bat_dau,
            gio_ket_thuc=data.gio_ket_thuc,
            exclude_id=bg.id,
        ):
            raise AppError(
                409,
                "CHONG_KHUNG_GIO_GIA",
                "Khung giờ bảng giá bị trùng hoặc giao với khung giờ đã cấu hình",
            )
        now = datetime.now(timezone.utc)
        end_time = max(now, bg.thoi_diem_hieu_luc + timedelta(microseconds=1))
        bg.hieu_luc_den = end_time
        self.repo.db.flush()
        new_bg = BangGia(
            id_co_so=cs.id,
            loai_san=data.loai_san,
            loai_ngay=data.loai_ngay,
            gio_bat_dau=data.gio_bat_dau,
            gio_ket_thuc=data.gio_ket_thuc,
            don_gia_co_ban=data.don_gia_co_ban,
            he_so_gia=data.he_so_gia,
            thoi_diem_hieu_luc=end_time,
            hieu_luc_den=None,
        )
        self.repo.db.add(new_bg)
        try:
            self.repo.db.commit()
        except IntegrityError:
            self.repo.db.rollback()
            raise AppError(
                409,
                "CHONG_KHUNG_GIO_GIA",
                "Khung giờ bảng giá bị trùng hoặc giao với khung giờ đã cấu hình",
            )
        self.repo.db.refresh(new_bg)
        return new_bg

    def xoa_bang_gia(self, user: NguoiDung, co_so_id: int, bang_gia_id: int) -> None:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        bg = self.repo.lay_bang_gia_theo_id(cs.id, bang_gia_id)
        if bg is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy cấu hình bảng giá")
        now = datetime.now(timezone.utc)
        bg.hieu_luc_den = max(now, bg.thoi_diem_hieu_luc + timedelta(microseconds=1))
        self.repo.db.commit()

    def them_san_con(
        self, user: NguoiDung, co_so_id: int, data: SanConRequest
    ) -> ChuSanCoSoResponse:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        if self.repo.kiem_tra_trung_ten_san_con(cs.id, data.ten):
            raise AppError(
                409,
                "TRUNG_TEN_SAN_CON",
                "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt",
                {"ten": "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt"},
            )
        self.repo.them_san_con(cs.id, data.ten, data.loai_san, data.mo_ta)
        try:
            self.repo.db.commit()
        except IntegrityError:
            self.repo.db.rollback()
            raise AppError(
                409,
                "TRUNG_TEN_SAN_CON",
                "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt",
                {"ten": "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt"},
            )
        return self._build_chu_san_response(cs)

    def cap_nhat_san_con(
        self, user: NguoiDung, co_so_id: int, san_con_id: int, data: SanConRequest
    ) -> ChuSanCoSoResponse:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        san_con = self.repo.lay_san_con_theo_id(cs.id, san_con_id)
        if san_con is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy sân con")
        if self.repo.kiem_tra_trung_ten_san_con(cs.id, data.ten, exclude_id=san_con.id):
            raise AppError(
                409,
                "TRUNG_TEN_SAN_CON",
                "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt",
                {"ten": "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt"},
            )
        san_con.ten = data.ten
        san_con.loai_san = data.loai_san
        san_con.mo_ta = data.mo_ta
        try:
            self.repo.db.commit()
        except IntegrityError:
            self.repo.db.rollback()
            raise AppError(
                409,
                "TRUNG_TEN_SAN_CON",
                "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt",
                {"ten": "Tên sân con đã tồn tại, vui lòng đặt tên phân biệt"},
            )
        return self._build_chu_san_response(cs)

    def doi_trang_thai_san_con(
        self,
        user: NguoiDung,
        co_so_id: int,
        san_con_id: int,
        trang_thai: TrangThaiSanCon,
    ) -> ChuSanCoSoResponse:
        cs = self._lay_co_so_chu_san_hoat_dong(user, co_so_id)
        san_con = self.repo.lay_san_con_theo_id(cs.id, san_con_id)
        if san_con is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy sân con")
        if trang_thai == TrangThaiSanCon.BAO_TRI and self.repo.co_lich_dat_sap_toi(san_con.id):
            raise AppError(
                409,
                "XUNG_DOT_LICH_DAT",
                "Không thể khóa sân bảo trì vì đang có lịch đặt sân của khách. "
                "Vui lòng hoàn tất hoặc thực hiện Hủy đặt sân trước khi bảo trì.",
            )
        san_con.trang_thai = trang_thai
        self.repo.db.commit()
        return self._build_chu_san_response(cs)

    def admin_danh_sach_co_so(
        self,
        *,
        trang_thai: TrangThaiCoSo | None = None,
        tu_khoa: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> AdminCoSoListResponse:
        co_so_list, total = self.repo.admin_danh_sach_co_so(
            trang_thai=trang_thai, tu_khoa=tu_khoa, page=page, page_size=page_size
        )
        if not co_so_list:
            return AdminCoSoListResponse(items=[], total=total, page=page, page_size=page_size)
        ids = [cs.id for cs in co_so_list]
        anh_map = self.repo.lay_anh_theo_co_so(ids)
        tien_ich_map = self.repo.lay_tien_ich_theo_co_so(ids)
        san_con_map = self.repo.lay_san_con_theo_co_so_map(ids)
        chu_san_map = self.repo.lay_chu_san_theo_ids([cs.id_chu_san for cs in co_so_list])
        items = [
            ChuSanCoSoResponse(
                id=cs.id,
                id_chu_san=cs.id_chu_san,
                ten_chu_san=chu_san_map[cs.id_chu_san].ten_hien_thi if cs.id_chu_san in chu_san_map else None,
                sdt_chu_san=chu_san_map[cs.id_chu_san].so_dien_thoai if cs.id_chu_san in chu_san_map else None,
                email_chu_san=chu_san_map[cs.id_chu_san].email if cs.id_chu_san in chu_san_map else None,
                ten=cs.ten,
                dia_chi=cs.dia_chi,
                quan_huyen=cs.quan_huyen,
                vi_do=cs.vi_do,
                kinh_do=cs.kinh_do,
                so_dien_thoai=cs.so_dien_thoai,
                mo_ta=cs.mo_ta,
                gio_mo=cs.gio_mo,
                gio_dong=cs.gio_dong,
                duong_dan_gpkd=cs.duong_dan_gpkd,
                trang_thai=cs.trang_thai,
                ly_do_tu_choi=cs.ly_do_tu_choi,
                ngay_duyet=cs.ngay_duyet,
                ngay_tao=cs.ngay_tao,
                anh=anh_map.get(cs.id, []),
                tien_ich=tien_ich_map.get(cs.id, []),
                san_con=san_con_map.get(cs.id, []),
            )
            for cs in co_so_list
        ]
        return AdminCoSoListResponse(items=items, total=total, page=page, page_size=page_size)

    def admin_duyet_co_so(
        self, admin_id: int, co_so_id: int, data: AdminDuyetCoSoRequest
    ) -> ChuSanCoSoResponse:
        cs = self.repo.lay_co_so_theo_id(co_so_id)
        if cs is None:
            raise AppError(404, "KHONG_TIM_THAY", "Không tìm thấy cơ sở sân")

        now = datetime.now(timezone.utc)
        if data.hanh_dong == "PHE_DUYET":
            if cs.trang_thai not in (TrangThaiCoSo.CHO_DUYET, TrangThaiCoSo.TU_CHOI):
                raise AppError(400, "TRANG_THAI_KHONG_HOP_LE", "Chỉ duyệt được hồ sơ đang chờ duyệt hoặc bị từ chối")
            cs.trang_thai = TrangThaiCoSo.DANG_HOAT_DONG
            cs.ly_do_tu_choi = None
            cs.id_nguoi_duyet = admin_id
            cs.ngay_duyet = now
            tieu_de = "Hồ sơ cơ sở sân đã được phê duyệt"
            noi_dung = f"Cơ sở '{cs.ten}' đã được phê duyệt và kích hoạt hoạt động."
        elif data.hanh_dong == "TU_CHOI":
            if cs.trang_thai != TrangThaiCoSo.CHO_DUYET:
                raise AppError(400, "TRANG_THAI_KHONG_HOP_LE", "Chỉ từ chối được hồ sơ đang chờ duyệt")
            cs.trang_thai = TrangThaiCoSo.TU_CHOI
            cs.ly_do_tu_choi = data.ly_do
            cs.id_nguoi_duyet = admin_id
            cs.ngay_duyet = now
            tieu_de = "Hồ sơ cơ sở sân bị từ chối"
            noi_dung = f"Cơ sở '{cs.ten}' bị từ chối. Lý do: {data.ly_do}"
        elif data.hanh_dong == "DINH_CHI":
            if cs.trang_thai != TrangThaiCoSo.DANG_HOAT_DONG:
                raise AppError(400, "TRANG_THAI_KHONG_HOP_LE", "Chỉ đình chỉ được cơ sở đang hoạt động")
            cs.trang_thai = TrangThaiCoSo.BI_DINH_CHI
            cs.ly_do_tu_choi = data.ly_do
            tieu_de = "Cơ sở sân bị đình chỉ hoạt động"
            noi_dung = f"Cơ sở '{cs.ten}' đã bị đình chỉ. Lý do: {data.ly_do}"
        else:  # MO_LAI
            if cs.trang_thai != TrangThaiCoSo.BI_DINH_CHI:
                raise AppError(400, "TRANG_THAI_KHONG_HOP_LE", "Chỉ mở lại được cơ sở đang bị đình chỉ")
            cs.trang_thai = TrangThaiCoSo.DANG_HOAT_DONG
            cs.ly_do_tu_choi = None
            tieu_de = "Cơ sở sân được mở lại hoạt động"
            noi_dung = f"Cơ sở '{cs.ten}' đã được gỡ đình chỉ và hoạt động trở lại."

        self.repo.db.add(
            ThongBao(
                id_nguoi_nhan=cs.id_chu_san,
                loai=LoaiThongBao.DUYET_SAN,
                tieu_de=tieu_de,
                noi_dung=noi_dung,
            )
        )
        self.repo.db.commit()
        self.repo.db.refresh(cs)
        return self._build_chu_san_response(cs)
