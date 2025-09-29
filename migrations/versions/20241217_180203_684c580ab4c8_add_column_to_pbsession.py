"""Add Column to PbSession

Revision ID: 684c580ab4c8
Revises: 8183f945c736
Create Date: 2024-12-17 18:02:03.647074

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '684c580ab4c8'
down_revision = '8183f945c736'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_sessions', sa.Column('order_placed', sa.Boolean(), default=False))

def downgrade():
    pass
