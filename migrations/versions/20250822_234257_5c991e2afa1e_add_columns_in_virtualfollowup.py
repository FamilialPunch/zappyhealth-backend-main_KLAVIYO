"""Add Columns In VirtualFollowUp

Revision ID: 5c991e2afa1e
Revises: 33c45743d436
Create Date: 2025-08-22 23:42:57.879110

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5c991e2afa1e'
down_revision = '33c45743d436'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column(
        'virtual_follow_ups',
        sa.Column('form_created_sms_sent', sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )
    op.add_column(
        'virtual_follow_ups',
        sa.Column('form_created_sms_sent_at', sa.DateTime(), nullable=True)
    )
    op.add_column(
        'virtual_follow_ups',
        sa.Column('form_reminder_sms_sent', sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )
    op.add_column(
        'virtual_follow_ups',
        sa.Column('form_reminder_sms_sent_at', sa.DateTime(), nullable=True)
    )

def downgrade():
    op.drop_column('virtual_follow_ups', 'form_reminder_sms_sent_at')
    op.drop_column('virtual_follow_ups', 'form_reminder_sms_sent')
    op.drop_column('virtual_follow_ups', 'form_created_sms_sent_at')
    op.drop_column('virtual_follow_ups', 'form_created_sms_sent')