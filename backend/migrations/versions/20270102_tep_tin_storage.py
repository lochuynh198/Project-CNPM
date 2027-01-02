"""Add PostgreSQL-backed file storage while preserving legacy paths.

Revision ID: 20270102_tep_tin
Revises: 20261224_domain
"""
from alembic import op
import sqlalchemy as sa

revision = "20270102_tep_tin"
down_revision = "20261224_domain"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tep_tin",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("ten_tep", sa.String(length=255), nullable=False),
        sa.Column("loai_mime", sa.String(length=100), nullable=False),
        sa.Column("kich_thuoc", sa.Integer(), nullable=False),
        sa.Column("du_lieu", sa.LargeBinary(), nullable=False),
        sa.Column(
            "ngay_tao",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kich_thuoc > 0 AND octet_length(du_lieu) = kich_thuoc",
            name="ck_tep_tin_kich_thuoc",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.alter_column("co_so_san", "duong_dan_gpkd", nullable=True)
    op.add_column("co_so_san", sa.Column("id_tep_tin_gpkd", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_co_so_san_tep_tin_gpkd",
        "co_so_san",
        "tep_tin",
        ["id_tep_tin_gpkd"],
        ["id"],
    )
    op.create_check_constraint(
        "ck_co_so_gpkd_co_tep",
        "co_so_san",
        "duong_dan_gpkd IS NOT NULL OR id_tep_tin_gpkd IS NOT NULL",
    )

    for table_name in ("anh_co_so", "anh_khieu_nai"):
        op.alter_column(table_name, "duong_dan", nullable=True)
        op.add_column(table_name, sa.Column("id_tep_tin", sa.BigInteger(), nullable=True))
        op.create_foreign_key(
            f"fk_{table_name}_tep_tin",
            table_name,
            "tep_tin",
            ["id_tep_tin"],
            ["id"],
        )
        op.create_check_constraint(
            f"ck_{table_name}_co_tep",
            table_name,
            "duong_dan IS NOT NULL OR id_tep_tin IS NOT NULL",
        )


def downgrade() -> None:
    for table_name in ("anh_khieu_nai", "anh_co_so"):
        op.drop_constraint(f"ck_{table_name}_co_tep", table_name, type_="check")
        op.drop_constraint(f"fk_{table_name}_tep_tin", table_name, type_="foreignkey")
        op.drop_column(table_name, "id_tep_tin")
        op.alter_column(table_name, "duong_dan", nullable=False)

    op.drop_constraint("ck_co_so_gpkd_co_tep", "co_so_san", type_="check")
    op.drop_constraint("fk_co_so_san_tep_tin_gpkd", "co_so_san", type_="foreignkey")
    op.drop_column("co_so_san", "id_tep_tin_gpkd")
    op.alter_column("co_so_san", "duong_dan_gpkd", nullable=False)
    op.drop_table("tep_tin")
