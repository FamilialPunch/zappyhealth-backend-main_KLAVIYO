"""Add Column To ClientRecord

Revision ID: c5dd070a14c6
Revises: 6b399e90f81c
Create Date: 2025-09-22 19:17:41.125718

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c5dd070a14c6'
down_revision = '6b399e90f81c'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'form_requests',
        sa.Column('notification_consent', sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )
    op.add_column(
        'client_record',
        sa.Column('notification_consent', sa.Boolean(), nullable=True)
    )


def downgrade():
    op.drop_column('form_requests', 'notification_consent')
    op.drop_column('client_record', 'notification_consent')
