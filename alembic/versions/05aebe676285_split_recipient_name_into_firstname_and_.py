"""split recipient_name into firstname and lastname

Revision ID: 05aebe676285
Revises: 9908c94ad5a7
Create Date: 2025-09-29 16:59:29.901075

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = "05aebe676285"
down_revision: Union[str, None] = "9908c94ad5a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _split_name(full_name: str) -> tuple[str | None, str | None]:
    """Split full name into firstname and lastname."""
    if not full_name:
        return None, None

    name = full_name.strip()
    if not name:
        return None, None

    parts = name.split(" ", 1)
    if len(parts) == 1:
        return None, parts[0]
    return parts[0], parts[1]


def upgrade() -> None:
    """Add recipient_firstname and recipient_lastname columns, migrate data from recipient_name."""
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("gift_vouchers")}

    # Add new columns if they don't exist
    if "recipient_firstname" not in columns:
        op.add_column(
            "gift_vouchers",
            sa.Column("recipient_firstname", sa.String(), nullable=True),
        )

    if "recipient_lastname" not in columns:
        op.add_column(
            "gift_vouchers",
            sa.Column("recipient_lastname", sa.String(), nullable=True),
        )

    # Refresh column list after adding new columns
    inspector = inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("gift_vouchers")}
    
    # Migrate data if recipient_name column exists
    if "recipient_name" in columns:
        gift_vouchers = table(
            "gift_vouchers",
            column("id", sa.Integer),
            column("recipient_name", sa.String),
            column("recipient_firstname", sa.String),
            column("recipient_lastname", sa.String),
        )

        # Get all rows with recipient_name data
        rows = bind.execute(
            sa.select(
                gift_vouchers.c.id,
                gift_vouchers.c.recipient_name,
            ).where(gift_vouchers.c.recipient_name.isnot(None))
        ).fetchall()

        # Migrate each row
        for row in rows:
            firstname, lastname = _split_name(row.recipient_name)
            bind.execute(
                gift_vouchers.update()
                .where(gift_vouchers.c.id == row.id)
                .values(
                    recipient_firstname=firstname,
                    recipient_lastname=lastname,
                )
            )

        # Drop the old column
        op.drop_column("gift_vouchers", "recipient_name")


def downgrade() -> None:
    """Restore recipient_name column and migrate data back."""
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("gift_vouchers")}

    # Add back the recipient_name column if it doesn't exist
    if "recipient_name" not in columns:
        op.add_column("gift_vouchers", sa.Column("recipient_name", sa.String(), nullable=True))

    gift_vouchers = table(
        "gift_vouchers",
        column("id", sa.Integer),
        column("recipient_name", sa.String),
        column("recipient_firstname", sa.String),
        column("recipient_lastname", sa.String),
    )

    # Migrate data back from firstname/lastname to full name
    rows = bind.execute(
        sa.select(
            gift_vouchers.c.id,
            gift_vouchers.c.recipient_firstname,
            gift_vouchers.c.recipient_lastname,
        ).where(
            gift_vouchers.c.recipient_firstname.isnot(None)
            | gift_vouchers.c.recipient_lastname.isnot(None)
        )
    ).fetchall()

    for row in rows:
        firstname = row.recipient_firstname or ""
        lastname = row.recipient_lastname or ""
        fullname = (firstname + " " + lastname).strip() or None
        bind.execute(
            gift_vouchers.update()
            .where(gift_vouchers.c.id == row.id)
            .values(recipient_name=fullname)
        )

    # Drop the split columns
    if "recipient_lastname" in columns:
        op.drop_column("gift_vouchers", "recipient_lastname")
    if "recipient_firstname" in columns:
        op.drop_column("gift_vouchers", "recipient_firstname")
