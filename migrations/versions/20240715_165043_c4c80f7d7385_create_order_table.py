"""Create Order table

Revision ID: c4c80f7d7385
Revises: e1e961e0720c
Create Date: 2024-07-15 16:50:43.476494

"""
from alembic import op
from sqlalchemy.dialects.postgresql import UUID
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'c4c80f7d7385'
down_revision = 'e1e961e0720c'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'order',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('order_date', sa.DateTime, nullable=False, default=datetime.utcnow),
        sa.Column('medication', sa.Text, nullable=False),
        sa.Column('vial_size', sa.String(50), nullable=False),
        sa.Column('initial_dose', sa.String(50), nullable=False),
        sa.Column('concentration_to_ghl', sa.String(50), nullable=False),
        sa.Column('order_status', sa.String(50), nullable=False),
        sa.Column('order_placed_date', sa.DateTime, nullable=False),
        sa.Column('tracking_number', sa.String(50), nullable=True),
        sa.Column('delivery_status', sa.String(50), nullable=True),
        sa.Column('bot_status', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, default=datetime.utcnow),
        sa.Column('updated_at', sa.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow),
    )

def downgrade():
    op.drop_table('order')