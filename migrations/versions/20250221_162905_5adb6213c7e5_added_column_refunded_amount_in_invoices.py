"""Added Column refunded amount in invoices

Revision ID: 5adb6213c7e5
Revises: e28609a7de9d
Create Date: 2025-02-21 16:29:05.170167

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5adb6213c7e5'
down_revision = 'e28609a7de9d'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_invoices', sa.Column('refunded', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('pb_invoices', sa.Column('refunded_amount', sa.Integer(), server_default='0', nullable=True))

def downgrade():
    pass
