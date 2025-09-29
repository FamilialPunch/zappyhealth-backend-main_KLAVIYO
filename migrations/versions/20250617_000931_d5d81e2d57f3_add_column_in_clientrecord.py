"""Add Column In ClientRecord

Revision ID: d5d81e2d57f3
Revises: 9a6707882717
Create Date: 2025-06-17 00:09:31.310329

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd5d81e2d57f3'
down_revision = '9a6707882717'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('absolute_id', sa.Integer(), nullable=True))

def downgrade():
    pass
