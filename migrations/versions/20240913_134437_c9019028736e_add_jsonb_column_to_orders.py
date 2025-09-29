"""Add Jsonb Column To Orders

Revision ID: c9019028736e
Revises: 35b100eb032f
Create Date: 2024-09-13 13:44:37.605105

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


# revision identifiers, used by Alembic.
revision = 'c9019028736e'
down_revision = '35b100eb032f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('order_json', JSONB, nullable=True))


def downgrade():
    pass
