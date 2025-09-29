"""Create Packages Table

Revision ID: e6ebee5d1eae
Revises: b80a17ab9fda
Create Date: 2024-10-15 12:23:32.494217

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = 'e6ebee5d1eae'
down_revision = 'b80a17ab9fda'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'packages',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('pb_package_id', UUID(as_uuid=True), sa.ForeignKey('pb_packages.id'), nullable=True),
        sa.Column('medication', sa.String(length=255), nullable=True),
        sa.Column('discount', sa.String(length=255), nullable=True),
        sa.Column('invoice_amount', sa.Float(), nullable=True),
        sa.Column('payment_plan_start_after', sa.Integer(), nullable=True),
        sa.Column('payment_plan_duration', sa.Integer(), nullable=True),
        sa.Column('payment_plan_amount', sa.Float(), nullable=True),
        sa.Column('payment_plan_2_duration', sa.Integer(), nullable=True),
        sa.Column('payment_plan_2_amount', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.add_column('form_requests', sa.Column('package_id', UUID(as_uuid=True), sa.ForeignKey('packages.id'), nullable=True))
    op.add_column('form_requests', sa.Column('discount', sa.String(300), nullable=True))


def downgrade():
    op.drop_table('packages')
