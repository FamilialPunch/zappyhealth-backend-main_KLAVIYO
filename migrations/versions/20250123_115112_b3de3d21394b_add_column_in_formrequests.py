"""Add Column in FormRequests

Revision ID: b3de3d21394b
Revises: 1601622b6f56
Create Date: 2025-01-23 11:51:12.112929

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b3de3d21394b'
down_revision = '1601622b6f56'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('starter_pack', sa.Boolean(), default=False))

def downgrade():
    pass
