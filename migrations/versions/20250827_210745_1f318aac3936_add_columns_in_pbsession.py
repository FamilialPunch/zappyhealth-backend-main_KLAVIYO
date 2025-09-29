"""Add Columns In PbSession

Revision ID: 1f318aac3936
Revises: 5b952655bd73
Create Date: 2025-08-27 21:07:45.720287

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1f318aac3936'
down_revision = '5b952655bd73'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'pb_sessions',
        sa.Column('session_reminder', sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )
    op.add_column(
        'pb_sessions',
        sa.Column('session_reminder_sent_at', sa.DateTime(), nullable=True)
    )

def downgrade():
    op.drop_column('pb_sessions', 'session_reminder')
    op.drop_column('pb_sessions', 'session_reminder_sent_at')
