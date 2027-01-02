"""Import every ORM model so metadata contains the complete PostgreSQL schema."""
from app.modules.tep_tin import models as tep_tin
from app.modules.co_so import models as co_so
from app.modules.dat_san import models as dat_san
from app.modules.keo import models as keo
from app.modules.khieu_nai import models as khieu_nai
from app.modules.tai_khoan import models as tai_khoan
from app.modules.thong_bao import models as thong_bao
from app.modules.uy_tin import models as uy_tin

__all__ = [
    "co_so",
    "tep_tin",
    "dat_san",
    "keo",
    "khieu_nai",
    "tai_khoan",
    "thong_bao",
    "uy_tin",
]
