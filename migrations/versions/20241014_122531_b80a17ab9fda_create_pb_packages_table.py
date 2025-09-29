"""Create Pb Packages Table

Revision ID: b80a17ab9fda
Revises: c3e0e9ab51fd
Create Date: 2024-10-14 12:25:31.667071

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = 'b80a17ab9fda'
down_revision = 'c3e0e9ab51fd'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pb_packages',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('package_id', sa.String(length=24), nullable=False, unique=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('sku', sa.String(length=255), nullable=True),
        sa.Column('is_shared', sa.Boolean(), nullable=True, default=False),
        sa.Column('is_subscription', sa.Boolean(), nullable=True, default=False),
        sa.Column('is_ongoing', sa.Boolean(), nullable=True, default=False),
        sa.Column('client_enrollment_enabled', sa.Boolean(), nullable=True, default=False),
        sa.Column('package_meta_data', JSONB, nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )


def downgrade():
    pass
