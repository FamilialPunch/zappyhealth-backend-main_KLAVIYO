"""Add new temp column in ic and vf

Revision ID: 27b64981a8ce
Revises: 32b66d69b905
Create Date: 2025-01-20 12:46:26.154869

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '27b64981a8ce'
down_revision = '32b66d69b905'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('has_order_temp', sa.Boolean(), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('order_placed_temp', sa.Boolean(), nullable=True))


def downgrade():
    pass
