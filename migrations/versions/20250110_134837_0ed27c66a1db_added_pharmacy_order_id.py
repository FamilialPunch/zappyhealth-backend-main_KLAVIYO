"""Added-pharmacy-order-id

Revision ID: 0ed27c66a1db
Revises: 2e8f8da19895
Create Date: 2025-01-10 13:48:37.907176

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0ed27c66a1db'
down_revision = '2e8f8da19895'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('pharmacy_order_id', sa.String(60), nullable=True))


def downgrade():
    op.drop_column('order', 'pharmacy_order_id')