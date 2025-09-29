"""Add Column In ClientRecord

Revision ID: 33c45743d436
Revises: 9d9eeac380bd
Create Date: 2025-08-19 21:04:54.935985

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '33c45743d436'
down_revision = '9d9eeac380bd'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('intercom_id', sa.String(32), nullable=True))

def downgrade():
    op.drop_column('client_record', 'intercom_id')
