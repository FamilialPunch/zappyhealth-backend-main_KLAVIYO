"""Add Column to PbInvoice

Revision ID: dc318fe1fedc
Revises: 5ca751d9b566
Create Date: 2024-11-15 00:26:53.987706

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dc318fe1fedc'
down_revision = '5ca751d9b566'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_invoices', sa.Column('ic_status', sa.Boolean(), default=False))
    op.add_column('pb_invoices', sa.Column('vf_status', sa.Boolean(), default=False))


def downgrade():
    pass
