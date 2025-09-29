"""Add Column to Order

Revision ID: 6481064d0e32
Revises: 811dea798ddf
Create Date: 2024-12-09 13:29:17.032893

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6481064d0e32'
down_revision = '811dea798ddf'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('order_source', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('reviewed_at', sa.DateTime(), nullable=True))

def downgrade():
    pass