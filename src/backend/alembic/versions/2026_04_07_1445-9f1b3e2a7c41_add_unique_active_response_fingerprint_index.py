"""add unique active response fingerprint index

Revision ID: 9f1b3e2a7c41
Revises: d8e8bb535aed
Create Date: 2026-04-07 14:45:00.000000+08:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f1b3e2a7c41'
down_revision: Union[str, None] = 'd8e8bb535aed'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        'uq_responses_active_survey_fingerprint',
        'responses',
        ['survey_id', 'submitter_fingerprint'],
        unique=True,
        postgresql_where=sa.text('deleted_at IS NULL'),
    )


def downgrade() -> None:
    op.drop_index(
        'uq_responses_active_survey_fingerprint',
        table_name='responses',
    )
