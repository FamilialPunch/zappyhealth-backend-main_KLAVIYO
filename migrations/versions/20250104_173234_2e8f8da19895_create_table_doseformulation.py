"""Create Table DoseFormulation

Revision ID: 2e8f8da19895
Revises: 90cdc64b23c7
Create Date: 2025-01-04 17:32:34.821597

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '2e8f8da19895'
down_revision = '90cdc64b23c7'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'dose_formulations',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.func.uuid_generate_v4(), nullable=False),
        sa.Column('medication_name', sa.String(length=255), nullable=False),
        sa.Column('dose', sa.String(length=50), nullable=False),
        sa.Column('concentration', sa.String(length=50), nullable=False),
        sa.Column('units', sa.String(length=50), nullable=False),
        sa.Column('vial_size', sa.String(length=50), nullable=False),
        sa.Column('quantity', sa.String(length=50), nullable=False),
        sa.Column('pharmacy_id', UUID(as_uuid=True), sa.ForeignKey('pharmacies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )

def downgrade():
    op.drop_table('dose_formulations')