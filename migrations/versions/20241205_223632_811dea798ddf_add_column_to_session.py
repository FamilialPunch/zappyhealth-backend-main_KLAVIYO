"""Add Column to Session

Revision ID: 811dea798ddf
Revises: 6b2443e93d69
Create Date: 2024-12-05 22:36:32.693639

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


# revision identifiers, used by Alembic.
revision = '811dea798ddf'
down_revision = '6b2443e93d69'
branch_labels = None
depends_on = None


def upgrade():
    pass
    op.alter_column('virtual_follow_ups', 'form_request_id',
                    existing_type=sa.String(),
                    nullable=True)
    op.alter_column('virtual_follow_ups', 'form_id',
                    existing_type=sa.String(),
                    nullable=True)
    op.alter_column('virtual_follow_ups', 'form_request_data',
                    existing_type=JSONB,
                    nullable=True)
    op.add_column('pb_sessions', sa.Column('session_type', sa.String(500), nullable=True))

def downgrade():
    pass
