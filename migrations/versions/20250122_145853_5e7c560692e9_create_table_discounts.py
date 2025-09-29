"""Create Table Discounts

Revision ID: 5e7c560692e9
Revises: 522422ab1b2b
Create Date: 2025-01-22 14:58:53.803361

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '5e7c560692e9'
down_revision = '522422ab1b2b'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'discounts',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('code', sa.String(length=255), unique=True, nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('amount', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('percentage', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

def downgrade():
    pass
