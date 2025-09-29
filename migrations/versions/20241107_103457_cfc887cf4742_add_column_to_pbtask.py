"""Add Column to PbTask

Revision ID: cfc887cf4742
Revises: 5a159afb2df4
Create Date: 2024-11-07 10:34:57.602831

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = 'cfc887cf4742'
down_revision = '5a159afb2df4'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_tasks', sa.Column('archived', sa.Boolean(), nullable=True, default=False))
    op.add_column('form_requests', sa.Column('pb_session_id', UUID(as_uuid=True), sa.ForeignKey('pb_sessions.id'), nullable=True))

def downgrade():
    pass
