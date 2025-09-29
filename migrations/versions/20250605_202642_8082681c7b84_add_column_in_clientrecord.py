"""Add Column In ClientRecord

Revision ID: 8082681c7b84
Revises: 9f0692dce0e8
Create Date: 2025-06-05 20:26:42.765436

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8082681c7b84'
down_revision = '9f0692dce0e8'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('client_record', sa.Column('verification_reminder', sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()))


def downgrade():
    op.drop_column('client_record', 'verification_reminder')