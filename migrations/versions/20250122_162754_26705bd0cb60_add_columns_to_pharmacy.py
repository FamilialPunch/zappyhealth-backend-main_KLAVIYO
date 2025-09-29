"""Add Columns To Pharmacy

Revision ID: 26705bd0cb60
Revises: 5e7c560692e9
Create Date: 2025-01-22 16:27:54.572118

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '26705bd0cb60'
down_revision = '5e7c560692e9'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('packages', 'state_invoice_amount', new_column_name='invoice_amount_redrock')
    op.alter_column('packages', 'state_payment_plan_amount', new_column_name='payment_plan_amount_redrock')
    op.add_column('packages', sa.Column('invoice_amount_vios', sa.Float(), nullable=True))
    op.add_column('packages', sa.Column('payment_plan_amount_vios', sa.Float(), nullable=True))
    op.add_column('packages', sa.Column('invoice_amount_starter', sa.Float(), nullable=True))

def downgrade():
    pass
