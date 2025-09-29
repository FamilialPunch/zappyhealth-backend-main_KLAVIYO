"""add column reviewed_at in virtual follow ups

Revision ID: aad4e109ecff
Revises: a02a096dfc70
Create Date: 2025-01-04 15:55:38.121032

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'aad4e109ecff'
down_revision = 'a02a096dfc70'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('reviewed_at', sa.DateTime(), nullable=True))


def downgrade():
    op.drop_column('virtual_follow_ups', 'reviewed_at')
