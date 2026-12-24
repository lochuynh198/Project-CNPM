from sqlalchemy import func, inspect, select

from app.core.database import Base
from app.modules.co_so.models import TienIch
from app.modules.tai_khoan.models import TrinhDo
from scripts.seed import seed_catalogs


def test_postgresql_schema_has_all_21_tables(database):
    assert len(Base.metadata.tables) == 21
    assert set(Base.metadata.tables).issubset(set(inspect(database).get_table_names()))


def test_seed_catalogs_is_idempotent(db):
    seed_catalogs(db)
    db.flush()
    seed_catalogs(db)
    db.flush()

    assert db.scalar(select(func.count()).select_from(TrinhDo)) == 14
    assert db.scalar(select(func.count()).select_from(TienIch)) == 5
