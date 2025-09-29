"""merge heads before recipient name split

Revision ID: 9908c94ad5a7
Revises: 367fcdaab18c, remove_recurrence_cols
Create Date: 2025-09-29 16:57:04.943438

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9908c94ad5a7'
down_revision: Union[str, None] = ('367fcdaab18c', 'remove_recurrence_cols')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
