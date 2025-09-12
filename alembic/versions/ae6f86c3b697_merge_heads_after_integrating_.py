"""merge heads after integrating practitioner-backoffice

Revision ID: ae6f86c3b697
Revises: 288638eb8ee7, 4546895b00fe
Create Date: 2025-09-12 09:51:28.683066

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ae6f86c3b697'
down_revision: Union[str, None] = ('288638eb8ee7', '4546895b00fe')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
