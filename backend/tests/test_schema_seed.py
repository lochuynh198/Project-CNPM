from sqlalchemy import LargeBinary, func, inspect, select

from app.core.database import Base
from app.modules.co_so.models import AnhCoSo, CoSoSan, TienIch
from app.modules.khieu_nai.models import AnhKhieuNai
from app.modules.tai_khoan.models import TrinhDo
from app.modules.tep_tin.models import TepTin
from scripts.seed import seed_catalogs


def test_postgresql_schema_has_all_22_tables(database):
    assert len(Base.metadata.tables) == 22
    assert set(Base.metadata.tables).issubset(set(inspect(database).get_table_names()))


def test_uploaded_files_are_stored_in_postgresql_and_linked_to_images():
    assert "tep_tin" in Base.metadata.tables
    assert TepTin.__table__.c.du_lieu.nullable is False
    assert isinstance(TepTin.__table__.c.du_lieu.type, LargeBinary)
    assert CoSoSan.__table__.c.id_tep_tin_gpkd.foreign_keys
    assert AnhCoSo.__table__.c.id_tep_tin.foreign_keys
    assert AnhKhieuNai.__table__.c.id_tep_tin.foreign_keys
    assert CoSoSan.__table__.c.duong_dan_gpkd.nullable
    assert AnhCoSo.__table__.c.duong_dan.nullable
    assert AnhKhieuNai.__table__.c.duong_dan.nullable


def test_seed_catalogs_is_idempotent(db):
    seed_catalogs(db)
    db.flush()
    seed_catalogs(db)
    db.flush()

    assert db.scalar(select(func.count()).select_from(TrinhDo)) == 14
    assert db.scalar(select(func.count()).select_from(TienIch)) == 5
