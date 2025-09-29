"""Add Columns to Orders

Revision ID: f9e7ed8d5e6e
Revises: e74162d14f74
Create Date: 2024-11-25 18:38:45.592193

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f9e7ed8d5e6e'
down_revision = 'e74162d14f74'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('order', sa.Column('ups_status', sa.String(200), nullable=True))
    op.add_column('order', sa.Column('ups_alert', sa.Boolean(), default=False))
    op.add_column('order', sa.Column('ups_alert_date', sa.DateTime(), nullable=True))

def downgrade():
    pass
