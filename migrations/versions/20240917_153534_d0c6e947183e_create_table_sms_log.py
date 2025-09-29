"""Create Table Sms Log

Revision ID: d0c6e947183e
Revises: c9019028736e
Create Date: 2024-09-17 15:35:34.387511

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'd0c6e947183e'
down_revision = 'c9019028736e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'sms_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('sms_sid', sa.String(255), nullable=False),
        sa.Column('to_number', sa.String(50), nullable=False),
        sa.Column('from_number', sa.String(50), nullable=False),
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('order_id', UUID(as_uuid=True), sa.ForeignKey('order.id'), nullable=True),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime, default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )


def downgrade():
    op.drop_table('sms_logs')