"""Add Reffrence Order Ids to order

Revision ID: 135535741b8f
Revises: 5b721341ff82
Create Date: 2024-09-24 15:55:31.118836

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, ARRAY


# revision identifiers, used by Alembic.
revision = '135535741b8f'
down_revision = '5b721341ff82'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('sms_sent', sa.Boolean(), nullable=True, server_default=sa.false()))
    # Step 1: Add the parent_order_id column (self-referencing foreign key)
    op.add_column('order', sa.Column('parent_order_id', UUID(as_uuid=True), sa.ForeignKey('order.id'), nullable=True))

    # Step 2: Add the reference_order_ids column (ARRAY of UUIDs to store child order IDs)
    op.add_column('order', sa.Column('reference_order_ids', ARRAY(UUID(as_uuid=True)), nullable=True))

def downgrade():
    # Step 1: Drop the reference_order_ids column
    op.drop_column('order', 'reference_order_ids')
    op.drop_column('order', 'sms_sent')

    # Step 2: Drop the parent_order_id column
    op.drop_column('order', 'parent_order_id')