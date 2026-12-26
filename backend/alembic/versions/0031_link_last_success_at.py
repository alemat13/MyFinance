"""bank account links: when the last successful sync ran

last_synced_at is stamped on failure too, so a sync after an expired consent
had no date to resume from and restarted at sync_from_date (MYF-98).

Revision ID: 0031
Revises: 0030
Create Date: 2026-12-26 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0031'
down_revision: Union[str, Sequence[str], None] = '0030'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('bank_account_links', sa.Column('last_success_at', sa.DateTime(), nullable=True))
    op.execute(
        "UPDATE bank_account_links SET last_success_at = last_synced_at "
        "WHERE last_sync_status = 'success'"
    )
    # A link whose last run failed kept no trace of its last success. The
    # newest booking date it imported is a safe stand-in: never later than
    # that success, so resuming there can't leave a gap.
    op.execute(
        "UPDATE bank_account_links SET last_success_at = ("
        "SELECT MAX(t.raw_booking_date) FROM transactions t "
        "WHERE t.account_id = bank_account_links.account_id "
        "AND t.external_id IS NOT NULL) "
        "WHERE last_sync_status = 'failed'"
    )


def downgrade() -> None:
    op.drop_column('bank_account_links', 'last_success_at')
