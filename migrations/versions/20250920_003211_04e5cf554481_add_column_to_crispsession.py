"""Add Column To CrispSession

Revision ID: 04e5cf554481
Revises: 7727c9b81bbc
Create Date: 2025-09-20 00:32:11.433557

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '04e5cf554481'
down_revision = '7727c9b81bbc'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('crisp_session', sa.Column('people_data', JSONB, nullable=True))
    op.add_column('crisp_session', sa.Column('conversation_data', JSONB, nullable=True))
    op.add_column(
        'crisp_session',
        sa.Column('people_id', sa.String(255), nullable=True, index=True)
    )
    op.add_column(
        'crisp_session',
        sa.Column('email', sa.String(255), nullable=True, index=True)
    )
    op.add_column(
        'crisp_session',
        sa.Column('phone_number', sa.String(255), nullable=True, index=True)
    )

def downgrade():
    pass
