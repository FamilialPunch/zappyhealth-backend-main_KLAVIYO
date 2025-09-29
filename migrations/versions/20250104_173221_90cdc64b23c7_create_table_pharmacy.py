
"""Create Table Pharmacy

Revision ID: 90cdc64b23c7
Revises: aad4e109ecff
Create Date: 2025-01-04 17:32:21.645561

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = '90cdc64b23c7'
down_revision = 'aad4e109ecff'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pharmacies',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.func.uuid_generate_v4(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('state_codes', ARRAY(sa.String), nullable=False),
        sa.Column('is_active', sa.Boolean, default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )

def downgrade():
    op.drop_table('pharmacies')