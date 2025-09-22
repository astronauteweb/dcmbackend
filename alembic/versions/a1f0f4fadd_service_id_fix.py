"""Ensure gift_vouchers.service_id exists with FK

Revision ID: a1f0f4fadd_service_id_fix
Revises: 0587d2cb1b9f
Create Date: 2025-09-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1f0f4fadd_service_id_fix'
down_revision: Union[str, None] = '0587d2cb1b9f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(bind, table_name: str, column_name: str) -> bool:
    insp = sa.inspect(bind)
    try:
        cols = [c.get("name") for c in insp.get_columns(table_name)]
        return column_name in cols
    except Exception:
        return False


def _has_constraint(bind, table_name: str, constraint_name: str) -> bool:
    try:
        res = bind.execute(
            sa.text(
                """
                SELECT 1
                FROM information_schema.table_constraints
                WHERE table_name = :table
                  AND constraint_name = :cname
                """
            ),
            {"table": table_name, "cname": constraint_name},
        ).fetchone()
        return res is not None
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()

    # 1) Add service_id column if missing
    if not _has_column(bind, "gift_vouchers", "service_id"):
        op.add_column("gift_vouchers", sa.Column("service_id", sa.Integer(), nullable=True))

    # 2) Create FK if missing
    if not _has_constraint(bind, "gift_vouchers", "fk_gift_vouchers_service_id"):
        op.create_foreign_key(
            "fk_gift_vouchers_service_id",
            "gift_vouchers",
            "services",
            ["service_id"],
            ["id"],
        )


def downgrade() -> None:
    bind = op.get_bind()

    # Drop FK if present
    if _has_constraint(bind, "gift_vouchers", "fk_gift_vouchers_service_id"):
        try:
            op.drop_constraint("fk_gift_vouchers_service_id", "gift_vouchers", type_="foreignkey")
        except Exception:
            pass

    # Drop column if present
    if _has_column(bind, "gift_vouchers", "service_id"):
        try:
            op.drop_column("gift_vouchers", "service_id")
        except Exception:
            pass
