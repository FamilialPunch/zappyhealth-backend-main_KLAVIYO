"""Add columns to CrispSession

Revision ID: c86a95dd6b87
Revises: c4c80f7d7385
Create Date: 2024-07-19 15:14:18.443610

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


# revision identifiers, used by Alembic.
revision = 'c86a95dd6b87'
down_revision = 'c4c80f7d7385'
branch_labels = None
depends_on = None

def upgrade():
    # Add new columns to CrispSession
    op.add_column('crisp_session', sa.Column('conversation_messages', JSONB, nullable=True))
    op.add_column('crisp_session', sa.Column('conversation_processed', sa.Boolean, nullable=True, default=False))


def downgrade():
    # Remove columns from CrispSession
    op.drop_column('crisp_session', 'conversation_messages')
    op.drop_column('crisp_session', 'conversation_processed')