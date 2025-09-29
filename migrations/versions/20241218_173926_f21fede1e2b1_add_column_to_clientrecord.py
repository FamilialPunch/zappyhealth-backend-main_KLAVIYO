"""Add Column to ClientREcord

Revision ID: f21fede1e2b1
Revises: 684c580ab4c8
Create Date: 2024-12-18 17:39:26.909657

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f21fede1e2b1'
down_revision = '684c580ab4c8'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('pro_rx_id', sa.String(100), nullable=True))
    op.alter_column('order', 'vial_size',
                    existing_type=sa.Integer(),
                    type_=sa.Float(),
                    existing_nullable=False)

def downgrade():
    pass
