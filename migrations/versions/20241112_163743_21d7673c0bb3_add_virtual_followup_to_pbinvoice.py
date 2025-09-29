"""Add virtual followup to PbInvoice

Revision ID: 21d7673c0bb3
Revises: f3c9257fcc62
Create Date: 2024-11-12 16:37:43.175933

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '21d7673c0bb3'
down_revision = 'f3c9257fcc62'
branch_labels = None
depends_on = None


def upgrade():
   op.add_column('pb_invoices', sa.Column('virtual_follow_up_id', UUID(as_uuid=True), sa.ForeignKey('virtual_follow_ups.id'), nullable=True))
   op.add_column('virtual_follow_ups', sa.Column('preferred_plan', sa.String(200), nullable=True))

def downgrade():
    pass
