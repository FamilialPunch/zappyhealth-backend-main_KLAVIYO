"""Create Table for Pb Sessions

Revision ID: 10b6ad4e845f
Revises: afec245fa20e
Create Date: 2024-10-01 15:41:08.288251

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = '10b6ad4e845f'
down_revision = 'afec245fa20e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pb_sessions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('session_id', sa.String(), unique=True, nullable=False),
        sa.Column('date_created', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('session_date', sa.DateTime(), nullable=False),
        sa.Column('upcoming', sa.Boolean(), nullable=True, default=True),
        sa.Column('cancelled', sa.Boolean(), nullable=True, default=False),
        sa.Column('time_zone', sa.String(length=50), nullable=True),
        sa.Column('duration', sa.Integer(), nullable=True),
        sa.Column('service_type', sa.String(length=50), nullable=True),
        sa.Column('confirmation_status', sa.String(length=50), nullable=True),
        sa.Column('client_confirmation_status', sa.String(length=50), nullable=True),
        sa.Column('session_data', JSONB, nullable=False),
    )


def downgrade():
    op.drop_table('pb_sessions')
