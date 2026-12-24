"""Add domain creation timestamps and idempotency indexes.

Revision ID: 20261224_domain
Revises: 547016e1adbc
"""
from alembic import op
import sqlalchemy as sa

revision = "20261224_domain"
down_revision = "547016e1adbc"
branch_labels = None
depends_on = None

DOMAIN_TABLES = (
    "ngay_le",
    "tien_ich",
    "co_so_san",
    "lich_su_khoa_tai_khoan",
    "thong_bao",
    "anh_co_so",
    "bang_gia",
    "co_so_tien_ich",
    "san_con",
    "dat_san",
    "giao_dich",
    "keo",
    "khieu_nai",
    "khung_gio_dat",
    "anh_khieu_nai",
    "danh_gia",
    "hoan_tien",
    "lich_su_uy_tin",
    "thanh_vien_keo",
)


def upgrade() -> None:
    for table_name in DOMAIN_TABLES:
        op.add_column(
            table_name,
            sa.Column(
                "ngay_tao",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
        )

    for transaction_type in ("COC", "THU_CON_LAI", "THANH_TOAN_DU"):
        index_name = f"uq_giao_dich_dat_san_{transaction_type.lower()}_thanh_cong"
        op.create_index(
            index_name,
            "giao_dich",
            ["id_dat_san"],
            unique=True,
            postgresql_where=sa.text(
                f"loai = '{transaction_type}' AND trang_thai = 'THANH_CONG'"
            ),
        )

    for source_column in ("id_dat_san", "id_keo", "id_khieu_nai"):
        op.create_index(
            f"uq_lich_su_uy_tin_nguoi_ly_do_{source_column}",
            "lich_su_uy_tin",
            ["id_nguoi_dung", "ly_do", source_column],
            unique=True,
            postgresql_where=sa.text(f"{source_column} IS NOT NULL"),
        )


def downgrade() -> None:
    for source_column in ("id_dat_san", "id_keo", "id_khieu_nai"):
        op.drop_index(
            f"uq_lich_su_uy_tin_nguoi_ly_do_{source_column}",
            table_name="lich_su_uy_tin",
        )

    for transaction_type in ("COC", "THU_CON_LAI", "THANH_TOAN_DU"):
        index_name = f"uq_giao_dich_dat_san_{transaction_type.lower()}_thanh_cong"
        op.drop_index(index_name, table_name="giao_dich")

    for table_name in reversed(DOMAIN_TABLES):
        op.drop_column(table_name, "ngay_tao")
