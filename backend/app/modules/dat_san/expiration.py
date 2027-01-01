from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.domain_enums import TacNhanHuyDatSan, TrangThaiDatSan
from app.modules.dat_san.models import DatSan, KhungGioDat


def giai_phong_giu_cho_het_han(
    db: Session, now: datetime | None = None
) -> int:
    current_time = now or security.now_utc()
    expired_ids = list(
        db.scalars(
            select(DatSan.id)
            .where(
                DatSan.trang_thai == TrangThaiDatSan.CHO_THANH_TOAN_COC,
                DatSan.het_han_giu_cho <= current_time,
            )
            .order_by(DatSan.id)
            .with_for_update(skip_locked=True)
        )
    )
    if not expired_ids:
        return 0

    db.execute(
        update(DatSan)
        .where(
            DatSan.id.in_(expired_ids),
            DatSan.trang_thai == TrangThaiDatSan.CHO_THANH_TOAN_COC,
        )
        .values(
            trang_thai=TrangThaiDatSan.DA_HUY,
            huy_boi=TacNhanHuyDatSan.HE_THONG,
            thoi_diem_huy=current_time,
        )
    )
    db.execute(
        update(KhungGioDat)
        .where(
            KhungGioDat.id_dat_san.in_(expired_ids),
            KhungGioDat.dang_giu.is_(True),
        )
        .values(dang_giu=False)
    )
    db.commit()
    return len(expired_ids)
