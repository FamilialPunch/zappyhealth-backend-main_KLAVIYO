"""Create CheckIn Table

Revision ID: 7230a55a5f4e
Revises: d358efb13366
Create Date: 2024-07-31 11:16:51.867750

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime


# revision identifiers, used by Alembic.
revision = '7230a55a5f4e'
down_revision = 'd358efb13366'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'check_in',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('weight', sa.Float(), nullable=True),
        sa.Column('satisfaction', sa.Integer(), nullable=True),
        sa.Column('medication', sa.String(50), nullable=True),
        sa.Column('last_vial_used', sa.Float(), nullable=True),
        sa.Column('mg_used', sa.Float(), nullable=True),
        sa.Column('mg_left', sa.Float(), nullable=True),
        sa.Column('adjusted_dose', sa.Float(), nullable=True),
        sa.Column('adjusted_units', sa.Float(), nullable=True),
        sa.Column('weeks_left', sa.Float(), nullable=True),
        sa.Column('placed_order_date', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )


def downgrade():
    op.drop_table('check_in')
