"""Add column for VirtualFollowUp

Revision ID: c655c66eff36
Revises: 9972e96be4d0
Create Date: 2024-11-18 11:53:54.326827

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c655c66eff36'
down_revision = '9972e96be4d0'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('order_placed', sa.Boolean(), default=False))


def downgrade():
    pass
