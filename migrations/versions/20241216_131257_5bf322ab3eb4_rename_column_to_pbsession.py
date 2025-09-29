"""Rename Column to PbSession

Revision ID: 5bf322ab3eb4
Revises: 9d6dacb49806
Create Date: 2024-12-16 13:12:57.389198

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = '5bf322ab3eb4'
down_revision = '9d6dacb49806'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('session_id', UUID(as_uuid=True), nullable=True))
    op.add_column('form_requests', sa.Column('session_id', UUID(as_uuid=True), nullable=True))

def downgrade():
    pass
