"""Added is_active column in packages

Revision ID: a707b4a9ed73
Revises: 2b36323b0489
Create Date: 2025-04-15 17:00:09.247955

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a707b4a9ed73'
down_revision = '2b36323b0489'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('packages', sa.Column('is_active', sa.Boolean(), server_default=sa.text('True')))


def downgrade():
    op.drop_column('packages', 'is_active')

