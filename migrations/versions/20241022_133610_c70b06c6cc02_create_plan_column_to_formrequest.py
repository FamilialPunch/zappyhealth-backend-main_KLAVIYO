"""Create Plan Column to FormRequest

Revision ID: c70b06c6cc02
Revises: 20017d2db6a0
Create Date: 2024-10-22 13:36:10.026545

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c70b06c6cc02'
down_revision = '20017d2db6a0'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('goals', sa.String(300), nullable=True))
    op.add_column('packages', sa.Column('plan', sa.String(300), nullable=True))


def downgrade():
    pass
