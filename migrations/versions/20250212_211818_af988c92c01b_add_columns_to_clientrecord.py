"""Add Columns To ClientRecord

Revision ID: af988c92c01b
Revises: af59ed3e1b9a
Create Date: 2025-02-12 21:18:18.114184

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'af988c92c01b'
down_revision = 'af59ed3e1b9a'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('id_uploaded', sa.Boolean(), default=False))
    op.add_column('client_record', sa.Column('id_verification_reminder_sent_at', sa.DateTime(), nullable=True))

def downgrade():
    pass
