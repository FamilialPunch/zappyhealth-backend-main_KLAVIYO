"""Add Column In PbInvoice

Revision ID: 914a818ceba1
Revises: 1171a533ab27
Create Date: 2025-05-08 18:55:27.936563

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '914a818ceba1'
down_revision = '1171a533ab27'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_invoices', sa.Column('invoice_number', sa.Text(), nullable=True))

def downgrade():
    op.drop_column('pb_invoices', 'invoice_number')
