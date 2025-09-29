"""Rename Columns of Order Table

Revision ID: 4e63d061129e
Revises: b40bfb8169b0
Create Date: 2024-08-02 10:46:50.332973

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4e63d061129e'
down_revision = 'b40bfb8169b0'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column('order', 'order_placed_date')
    op.alter_column('order', 'delivery_status', new_column_name='status')
    op.alter_column('order', 'medication_type', new_column_name='medication')


def downgrade():
    op.add_column('order', sa.Column('order_placed_date', sa.DateTime(), nullable=True))
    op.alter_column('order', 'status', new_column_name='delivery_status')
    op.alter_column('order', 'medication', new_column_name='medication_type')
