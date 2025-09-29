"""Add column for VirtualFollowUp

Revision ID: 9972e96be4d0
Revises: e8c640798a9f
Create Date: 2024-11-16 09:38:51.605955

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9972e96be4d0'
down_revision = 'e8c640798a9f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('order_date', sa.DateTime(), nullable=True))


def downgrade():
    pass
