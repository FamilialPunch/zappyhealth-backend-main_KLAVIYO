"""Add or remove colunms in Check IN

Revision ID: dcdd9f4fa3ca
Revises: 135535741b8f
Create Date: 2024-09-25 12:21:21.928104

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dcdd9f4fa3ca'
down_revision = '135535741b8f'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column('check_in', 'mg_used')
    op.drop_column('check_in', 'mg_left')
    op.drop_column('check_in', 'placed_order_date')
    op.drop_column('check_in', 'weeks_left')
    op.add_column('form_requests', sa.Column('prescription_notes', sa.Text(), nullable=True))


def downgrade():
    pass
