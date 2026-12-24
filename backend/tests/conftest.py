import os

import pytest
from sqlalchemy import text

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")
url = os.environ.get("TEST_DATABASE_URL", "")
if not url.rsplit("/", 1)[-1].split("?")[0].endswith("_test"):
    pytest.exit("Đặt TEST_DATABASE_URL tới một CSDL có tên kết thúc bằng _test (sẽ bị xóa dữ liệu).", 2)
os.environ["DATABASE_URL"] = url

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import Base, get_engine  # noqa: E402
from app.main import app  # noqa: E402
from scripts.seed import seed_catalogs  # noqa: E402


@pytest.fixture(autouse=True)
def database():
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    engine.dispose()  # bỏ kết nối cũ: psycopg còn nhớ kiểu enum đã bị xóa
    with Session(engine) as db:
        seed_catalogs(db)
        db.commit()
    yield engine


@pytest.fixture
def db(database):
    with Session(database) as session:
        yield session


@pytest.fixture
def client():
    return TestClient(app)
