"""create_client_record_table

Revision ID: 827d63f8e576
Revises: 
Create Date: 2024-06-17 13:21:20.241014

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


# revision identifiers, used by Alembic.
revision = '827d63f8e576'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'client_record',
        sa.Column('id', sa.String(24), primary_key=True),
        sa.Column('related_tags', ARRAY(sa.String(24))),
        sa.Column('date_created', sa.DateTime, nullable=False),
        sa.Column('time_zone', sa.String(50)),
        sa.Column('user_id', sa.String(24)),
        sa.Column('user_email', sa.String(255)),
        sa.Column('first_name', sa.String(50)),
        sa.Column('last_name', sa.String(50)),
        sa.Column('email', sa.String(255)),
        sa.Column('mobile_phone', sa.String(20)),
        sa.Column('secondary_contacts', JSONB),
        sa.Column('emergency_contacts', JSONB),
        sa.Column('healthcare_providers', JSONB),
        sa.Column('is_child_record', sa.Boolean, nullable=False, default=False),
        sa.Column('is_active', sa.Boolean, nullable=False, default=False),
        sa.Column('invitation_sent', sa.Boolean, nullable=False, default=False),
        sa.Column('status', sa.String(50)),
        sa.Column('record_created', sa.DateTime),
        sa.Column('record_modified', sa.DateTime),
        sa.Column('last_activity_date', sa.DateTime)
    )


def downgrade():
    op.drop_table('client_record')
