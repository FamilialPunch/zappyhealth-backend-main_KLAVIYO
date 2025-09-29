"""Add columns for Vf

Revision ID: efa8777df685
Revises: dc318fe1fedc
Create Date: 2024-11-15 21:59:45.086702

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'efa8777df685'
down_revision = 'dc318fe1fedc'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('plan_name', sa.String(300), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('next_invoice_amount', sa.Integer(), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('next_payment_date', sa.DateTime(), nullable=True))


def downgrade():
    pass
