"""Add columns for PbInvoices

Revision ID: e8c640798a9f
Revises: efa8777df685
Create Date: 2024-11-15 23:08:15.368905

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e8c640798a9f'
down_revision = 'efa8777df685'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_invoices', sa.Column('date_created', sa.DateTime(), nullable=True))
    op.add_column('pb_invoices', sa.Column('date_modified', sa.DateTime(), nullable=True))

def downgrade():
    pass
