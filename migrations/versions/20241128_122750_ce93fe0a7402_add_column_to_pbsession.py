"""Add Column to PbSession

Revision ID: ce93fe0a7402
Revises: a5f0680f3077
Create Date: 2024-11-28 12:27:50.068383

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = 'ce93fe0a7402'
down_revision = 'a5f0680f3077'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_sessions', sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))
    # op.add_column('pb_tasks', sa.Column('date_created', sa.DateTime(), nullable=True))
    op.add_column('pb_tasks', sa.Column('date_modified', sa.DateTime(), nullable=True))

def downgrade():
    pass
