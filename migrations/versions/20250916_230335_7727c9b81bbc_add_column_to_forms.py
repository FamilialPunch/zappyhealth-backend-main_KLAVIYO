"""Add Column To Forms

Revision ID: 7727c9b81bbc
Revises: f54b588cb4ee
Create Date: 2025-09-16 23:03:35.954106

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7727c9b81bbc'
down_revision = 'f54b588cb4ee'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('reviewed_by_user_id', sa.UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('reviewed_by_user_id', sa.UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))

def downgrade():
    pass
