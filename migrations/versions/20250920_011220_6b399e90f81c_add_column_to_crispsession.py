"""Add Column To CrispSession

Revision ID: 6b399e90f81c
Revises: 04e5cf554481
Create Date: 2025-09-20 01:12:20.414035

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '6b399e90f81c'
down_revision = '04e5cf554481'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('crisp_session', sa.Column('raw_message_data', JSONB, nullable=True))

def downgrade():
    pass
