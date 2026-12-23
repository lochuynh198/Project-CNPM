"""Baseline for the existing account and skill-level schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_account_schema"
down_revision = None
branch_labels = None
depends_on = None

vai_tro = postgresql.ENUM(
    "NGUOI_CHOI", "CHU_SAN", "ADMIN", name="vai_tro", create_type=False
)
trang_thai_tai_khoan = postgresql.ENUM(
    "HOAT_DONG", "TAM_KHOA", "KHOA_VINH_VIEN",
    name="trang_thai_tai_khoan",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    vai_tro.create(bind, checkfirst=True)
    trang_thai_tai_khoan.create(bind, checkfirst=True)

    op.create_table(
        "trinh_do",
        sa.Column("ma", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("ten", sa.String(length=50), nullable=False),
        sa.Column(
            "ngay_tao",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("ma BETWEEN 1 AND 14", name="ck_trinh_do_ma"),
        sa.PrimaryKeyConstraint("ma"),
    )
    op.create_table(
        "nguoi_dung",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("ten_hien_thi", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("so_dien_thoai", sa.CHAR(length=10), nullable=False),
        sa.Column("mat_khau_hash", sa.CHAR(length=60), nullable=False),
        sa.Column("vai_tro", vai_tro, nullable=False),
        sa.Column("ma_trinh_do", sa.SmallInteger(), nullable=True),
        sa.Column(
            "diem_uy_tin",
            sa.SmallInteger(),
            server_default=sa.text("90"),
            nullable=False,
        ),
        sa.Column(
            "trang_thai",
            trang_thai_tai_khoan,
            server_default=sa.text("'HOAT_DONG'"),
            nullable=False,
        ),
        sa.Column("khoa_den", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ngay_cap_nhat", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "so_lan_dang_nhap_sai",
            sa.SmallInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("khoa_dang_nhap_den", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "ngay_tao",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "email LIKE '%@gmail.com'", name="ck_nguoi_dung_email"
        ),
        sa.CheckConstraint(
            "so_dien_thoai ~ '^[0-9]{10}$'", name="ck_nguoi_dung_sdt"
        ),
        sa.CheckConstraint(
            "diem_uy_tin BETWEEN 0 AND 100", name="ck_nguoi_dung_uy_tin"
        ),
        sa.CheckConstraint(
            "so_lan_dang_nhap_sai >= 0", name="ck_nguoi_dung_sai"
        ),
        sa.ForeignKeyConstraint(["ma_trinh_do"], ["trinh_do.ma"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("so_dien_thoai"),
        sa.UniqueConstraint("ten_hien_thi"),
    )
    op.create_index(
        "ix_nguoi_dung_diem_uy_tin", "nguoi_dung", ["diem_uy_tin"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_nguoi_dung_diem_uy_tin", table_name="nguoi_dung")
    op.drop_table("nguoi_dung")
    op.drop_table("trinh_do")
    trang_thai_tai_khoan.drop(op.get_bind(), checkfirst=True)
    vai_tro.drop(op.get_bind(), checkfirst=True)
