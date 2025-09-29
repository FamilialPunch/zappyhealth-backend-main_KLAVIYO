"""Add Columns To Orders

Revision ID: 260872ab2edb
Revises: 8ae562baf97e
Create Date: 2025-03-18 09:45:46.770592

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '260872ab2edb'
down_revision = '8ae562baf97e'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('quantity', sa.Integer(), nullable=True))
    op.add_column('order', sa.Column('plan_duration', sa.Integer(), nullable=True))

def downgrade():
    pass