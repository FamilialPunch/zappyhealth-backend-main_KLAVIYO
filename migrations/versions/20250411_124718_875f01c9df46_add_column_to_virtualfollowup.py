"""Add Column To VirtualFollowUp

Revision ID: 875f01c9df46
Revises: 2aba9c91b111
Create Date: 2025-04-11 12:47:18.612803

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '875f01c9df46'
down_revision = '2aba9c91b111'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('switch_to_combo_medication', sa.Boolean(), default=False))

def downgrade():
    pass
