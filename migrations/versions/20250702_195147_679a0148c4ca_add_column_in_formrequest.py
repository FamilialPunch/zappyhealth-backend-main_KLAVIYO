"""Add Column In FormRequest

Revision ID: 679a0148c4ca
Revises: d5d81e2d57f3
Create Date: 2025-07-02 19:51:47.625309

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '679a0148c4ca'
down_revision = 'd5d81e2d57f3'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('contraindications', sa.Text(), nullable=True))

def downgrade():
    pass