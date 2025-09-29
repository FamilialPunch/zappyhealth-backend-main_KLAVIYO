"""Create PbClientPackage

Revision ID: 5ca751d9b566
Revises: 21d7673c0bb3
Create Date: 2024-11-14 23:16:07.438250

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from datetime import datetime
# revision identifiers, used by Alembic.
revision = '5ca751d9b566'
down_revision = '21d7673c0bb3'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pb_client_packages',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.func.uuid_generate_v4(), nullable=False),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=True),
        sa.Column('pb_client_package_id', sa.String(length=24), unique=True, nullable=False),
        sa.Column('pb_package_id', UUID(as_uuid=True), sa.ForeignKey('pb_packages.id'), nullable=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('payment_status', sa.String(length=255), nullable=True),
        sa.Column('confirmation_status', sa.String(length=255), nullable=True),
        sa.Column('hasSessionHistory', sa.Boolean(), default=False),
        sa.Column('is_subscription', sa.Boolean(), default=False),
        sa.Column('cancellable', sa.Boolean(), default=False),
        sa.Column('confirmed', sa.Boolean(), default=False),
        sa.Column('is_ongoing', sa.Boolean(), default=False),
        sa.Column('pb_client_meta_data', JSONB, nullable=False),
        sa.Column('date_created', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('date_modified', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )

def downgrade():
    op.drop_table('pb_client_packages')