"""Add Columns To FormRequest

Revision ID: 1601622b6f56
Revises: 26705bd0cb60
Create Date: 2025-01-22 17:01:47.302471

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = '1601622b6f56'
down_revision = '26705bd0cb60'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('promo_code', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('discount_dict', JSONB, nullable=True))


def downgrade():
    pass
    
