"""bank sync failure alerts: failures in a row per link, who gets the email

Revision ID: 0032
Revises: 0031
Create Date: 2026-12-30 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0032'
down_revision: Union[str, Sequence[str], None] = '0031'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'bank_account_links',
        sa.Column('consecutive_failures', sa.Integer(), server_default='0', nullable=False),
    )
    op.add_column('bank_account_links', sa.Column('failure_alerted_at', sa.DateTime(), nullable=True))
    # A link failing right now has at least one failure behind it.
    op.execute(
        "UPDATE bank_account_links SET consecutive_failures = 1 WHERE last_sync_status = 'failed'"
    )
    op.add_column(
        'email_alerts',
        sa.Column('sync_failures', sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column('email_alerts', 'sync_failures')
    op.drop_column('bank_account_links', 'failure_alerted_at')
    op.drop_column('bank_account_links', 'consecutive_failures')
