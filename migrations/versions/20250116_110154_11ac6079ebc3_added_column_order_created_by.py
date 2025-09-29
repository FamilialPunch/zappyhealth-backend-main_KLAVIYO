"""Added column order created by

Revision ID: 11ac6079ebc3
Revises: 0ed27c66a1db
Create Date: 2025-01-16 11:01:54.276366

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '11ac6079ebc3'
down_revision = '0ed27c66a1db'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('created_by', sa.String(200), nullable=True))


def downgrade():
    pass
