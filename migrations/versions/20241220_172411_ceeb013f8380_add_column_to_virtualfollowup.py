"""Add Column to VirtualFollowUp

Revision ID: ceeb013f8380
Revises: f21fede1e2b1
Create Date: 2024-12-20 17:24:11.902068

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ceeb013f8380'
down_revision = 'f21fede1e2b1'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('order_note_id', sa.String(32), nullable=True))

def downgrade():
    pass
