"""merge initial_schema and questionnaires

Revision ID: 52d88b7bf1bd
Revises: add_questionnaires, 0403522a416c
Create Date: 2025-09-10 20:30:20.973271

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '52d88b7bf1bd'
down_revision: Union[str, None] = ('add_questionnaires', '0403522a416c')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
