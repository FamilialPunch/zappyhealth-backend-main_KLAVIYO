"""Add Columns To FormRequests

Revision ID: 540779cda387
Revises: 7de612d4331a
Create Date: 2025-01-27 17:55:06.835801

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '540779cda387'
down_revision = '7de612d4331a'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('session_note_sms_send', sa.Boolean(), default=False))


def downgrade():
    pass