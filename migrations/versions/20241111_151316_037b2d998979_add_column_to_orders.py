"""Add Column to Orders

Revision ID: 037b2d998979
Revises: 1580cf7eeb74
Create Date: 2024-11-11 15:13:16.900630

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '037b2d998979'
down_revision = 'cfc887cf4742'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('added_to_sheet', sa.Boolean(), nullable=True, default=False))
    op.add_column('pb_invoices', sa.Column('pb_invoice_metadata', JSONB, nullable=True))

def downgrade():
    pass
