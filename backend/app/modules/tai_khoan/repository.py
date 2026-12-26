from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.tai_khoan.models import NguoiDung, TrangThaiTaiKhoan, TrinhDo, VaiTro


class TaiKhoanRepository:
    def __init__(self, db: Session):
        self.db = db

    def tim_theo_email_de_cap_nhat(self, email: str) -> NguoiDung | None:
        # FOR UPDATE: đếm số lần sai chính xác khi có nhiều request đồng thời
        return self.db.scalar(select(NguoiDung).where(NguoiDung.email == email).with_for_update())

    def truong_bi_trung(self, *, bo_qua_id: int | None = None, **gia_tri: str) -> list[str]:
        trung = []
        for ten, value in gia_tri.items():
            column = getattr(NguoiDung, ten)
            stmt = select(NguoiDung.id).where(column == value)
            if bo_qua_id is not None:
                stmt = stmt.where(NguoiDung.id != bo_qua_id)
            if self.db.scalar(stmt.limit(1)) is not None:
                trung.append(ten)
        return trung

    def them(self, user: NguoiDung) -> None:
        self.db.add(user)

    def trinh_do(self, ma: int) -> TrinhDo | None:
        return self.db.get(TrinhDo, ma)

    def danh_sach_trinh_do(self) -> list[TrinhDo]:
        return list(self.db.scalars(select(TrinhDo).order_by(TrinhDo.ma.desc())))

    def tim_nguoi_dung_theo_id(self, user_id: int) -> NguoiDung | None:
        return self.db.get(NguoiDung, user_id)

    def admin_danh_sach_nguoi_dung(
        self,
        *,
        tu_khoa: str | None = None,
        vai_tro: VaiTro | None = None,
        trang_thai: TrangThaiTaiKhoan | None = None,
        uy_tin_duoi_60: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[NguoiDung], int]:
        filters = []
        if tu_khoa:
            kw = f"%{tu_khoa.strip()}%"
            filters.append(
                or_(
                    NguoiDung.ten_hien_thi.ilike(kw),
                    NguoiDung.email.ilike(kw),
                    NguoiDung.so_dien_thoai.ilike(kw),
                )
            )
        if vai_tro is not None:
            filters.append(NguoiDung.vai_tro == vai_tro)
        if trang_thai is not None:
            filters.append(NguoiDung.trang_thai == trang_thai)
        if uy_tin_duoi_60:
            filters.append(NguoiDung.vai_tro == VaiTro.NGUOI_CHOI)
            filters.append(NguoiDung.diem_uy_tin < 60)

        total = self.db.scalar(select(func.count()).select_from(NguoiDung).where(*filters)) or 0
        stmt = (
            select(NguoiDung)
            .where(*filters)
            .order_by(NguoiDung.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt)), total
