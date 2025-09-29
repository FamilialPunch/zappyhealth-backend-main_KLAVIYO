"""Add Column In PbInvoice

Revision ID: 04eef9f175e8
Revises: 914a818ceba1
Create Date: 2025-05-16 16:48:42.353503

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

# revision identifiers, used by Alembic.
revision = '04eef9f175e8'
down_revision = '914a818ceba1'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_invoices', sa.Column('reminder_metadata', JSONB, nullable=True))


def downgrade():
    op.drop_column('pb_invoices', 'reminder_metadata')
