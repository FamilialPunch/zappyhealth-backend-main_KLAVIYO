"""Add form id in packages

Revision ID: 522422ab1b2b
Revises: 27b64981a8ce
Create Date: 2025-01-20 17:33:52.776676

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '522422ab1b2b'
down_revision = '27b64981a8ce'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('packages', sa.Column('state_invoice_amount', sa.Float(), nullable=True))
    op.add_column('packages', sa.Column('state_payment_plan_amount', sa.Float(), nullable=True))


def downgrade():
    pass
