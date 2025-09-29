"""Add Columns To PbSession

Revision ID: f9a03a20b14a
Revises: 3eddeb8d3170
Create Date: 2025-03-07 11:32:08.950387

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f9a03a20b14a'
down_revision = '3eddeb8d3170'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_sessions', sa.Column('no_order_required', sa.Boolean(), default=False))

def downgrade():
    op.drop_column('pb_sessions', 'no_order_required')
