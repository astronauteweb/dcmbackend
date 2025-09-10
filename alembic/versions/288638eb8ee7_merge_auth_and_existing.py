"""merge_auth_and_existing

Revision ID: 288638eb8ee7
Revises: 001_add_auth_models, 0403522a416c, add_questionnaires
Create Date: 2025-09-10 10:28:38.237473

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '288638eb8ee7'
down_revision: Union[str, None] = ('001_add_auth_models', '0403522a416c', 'add_questionnaires')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
