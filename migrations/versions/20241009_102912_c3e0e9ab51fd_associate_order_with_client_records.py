"""Associate Order with client records

Revision ID: c3e0e9ab51fd
Revises: a7dca45208a0
Create Date: 2024-10-09 10:29:12.299116

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c3e0e9ab51fd'
down_revision = 'a7dca45208a0'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('sms_logs', sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=True))


def downgrade():
    pass
