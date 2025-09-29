"""Rename and Add new Columns

Revision ID: 315864e1ecb1
Revises: be2c94b4763f
Create Date: 2024-07-23 17:59:59.285279

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '315864e1ecb1'
down_revision = 'be2c94b4763f'
branch_labels = None
depends_on = None


def upgrade():
    # Delete columns
    op.drop_column('order', 'medication')
    op.drop_column('order', 'concentration_to_ghl')
    op.drop_column('order', 'bot_status')

    # Add new columns
    op.add_column('order', sa.Column('pharmacy', sa.String(100), nullable=True))
    op.add_column('order', sa.Column('shipping_carrier', sa.String(100), nullable=True))


def downgrade():
    # Revert the changes made in the upgrade function
    op.add_column('order', sa.Column('medication', sa.Text, nullable=False))
    op.add_column('order', sa.Column('concentration_to_ghl', sa.String(50), nullable=False))
    op.add_column('order', sa.Column('bot_status', sa.String(50), nullable=True))

    op.drop_column('order', 'pharmacy')
    op.drop_column('order', 'shipping_carrier')
