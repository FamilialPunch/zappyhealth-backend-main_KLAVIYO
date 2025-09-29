"""Add Columns In ClientRecord

Revision ID: 5b952655bd73
Revises: 5c991e2afa1e
Create Date: 2025-08-26 21:18:30.446190

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5b952655bd73'
down_revision = '5c991e2afa1e'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'client_record',
        sa.Column('cancel_tag', sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )

def downgrade():
    op.drop_column('client_record', 'cancel_tag')
