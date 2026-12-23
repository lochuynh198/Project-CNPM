from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.tai_khoan.models import NguoiDung, TrinhDo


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
