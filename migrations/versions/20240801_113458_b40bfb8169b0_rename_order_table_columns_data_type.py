"""Rename Order Table Columns Data Type

Revision ID: b40bfb8169b0
Revises: 7230a55a5f4e
Create Date: 2024-08-01 11:34:58.490095

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b40bfb8169b0'
down_revision = '7230a55a5f4e'
branch_labels = None
depends_on = None



def upgrade():
    # Drop the existing columns
    op.drop_column('order', 'vial_size')
    op.drop_column('order', 'initial_dose')

    # Add the columns with the new data types and default values
    op.add_column('order', sa.Column('vial_size', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('order', sa.Column('initial_dose', sa.Float(), nullable=False, server_default='0'))

def downgrade():
    # Drop the new columns
    op.drop_column('order', 'vial_size')
    op.drop_column('order', 'initial_dose')

    # Recreate the columns with the old data types
    op.add_column('order', sa.Column('vial_size', sa.String(length=50), nullable=False, server_default='0'))
    op.add_column('order', sa.Column('initial_dose', sa.String(length=50), nullable=False, server_default='0'))