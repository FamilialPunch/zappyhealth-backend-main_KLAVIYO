"""Add created_by_user_id to order table

Revision ID: 32b66d69b905
Revises: 11ac6079ebc3
Create Date: 2025-01-17 10:44:27.262406

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '32b66d69b905'
down_revision = '11ac6079ebc3'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('created_by_user_id', sa.UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))


def downgrade():
    pass
