"""Add Columns To Packages

Revision ID: 7de612d4331a
Revises: b3de3d21394b
Create Date: 2025-01-23 17:10:09.571276

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7de612d4331a'
down_revision = 'b3de3d21394b'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('packages', 'invoice_amount_starter', new_column_name='invoice_amount_starter_redrock')
    op.add_column('packages', sa.Column('invoice_amount_starter_vios', sa.Float(), nullable=True))
    op.add_column('packages', sa.Column('invoice_amount_starter', sa.Float(), nullable=True))


def downgrade():
    pass