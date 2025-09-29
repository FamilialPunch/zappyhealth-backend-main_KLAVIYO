"""Create Table FollowUps

Revision ID: f3c9257fcc62
Revises: 037b2d998979
Create Date: 2024-11-12 16:02:24.539833

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = 'f3c9257fcc62'
down_revision = '037b2d998979'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'virtual_follow_ups',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.func.uuid_generate_v4(), nullable=False),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('form_request_id', sa.String(), unique=True, nullable=False),
        sa.Column('form_id', sa.String(), nullable=False),
        sa.Column('form_request_data', JSONB, nullable=False),
        sa.Column('vf_interval_history', sa.Text(), nullable=True),
        sa.Column('vf_weight_loss_history', sa.Text(), nullable=True),
        sa.Column('message_to_patient', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('send_review', sa.Boolean(), nullable=True, default=False),
        sa.Column('submit', sa.Boolean(), nullable=True, default=False),
        sa.Column('medication', sa.String(200), nullable=True),
        sa.Column('dose', sa.String(200), nullable=True),
        sa.Column('weight', sa.String(), nullable=True),
        sa.Column('satisfaction', sa.String(), nullable=True),
        sa.Column('appetite_suppression', sa.String(50), nullable=True),
        sa.Column('side_effects', sa.String(), nullable=True),
        sa.Column('goals', sa.String(300), nullable=True),
        sa.Column('service', sa.String(200), nullable=True),
        sa.Column('completed', sa.Boolean(), nullable=True),
        sa.Column('status', sa.String(50), nullable=True, default="Pending"),
        sa.Column('ai_processed', sa.Boolean(), nullable=True, default=False),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True),
        sa.Column('package_id', UUID(as_uuid=True), sa.ForeignKey('packages.id'), nullable=True),
        sa.Column('pb_session_id', UUID(as_uuid=True), sa.ForeignKey('pb_sessions.id'), nullable=True),
        sa.Column('pb_invoices', sa.String(), nullable=True),  # Assuming pb_invoices is a relationship, handle in app code
    )

def downgrade():
    op.drop_table('virtual_follow_ups')