"""Added blacklisted column in client-record

Revision ID: 5889f188ea0b
Revises: 5adb6213c7e5
Create Date: 2025-03-05 12:23:49.894181

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5889f188ea0b'
down_revision = '5adb6213c7e5'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('blacklisted', sa.Boolean(), default=False))


def downgrade():
    pass
