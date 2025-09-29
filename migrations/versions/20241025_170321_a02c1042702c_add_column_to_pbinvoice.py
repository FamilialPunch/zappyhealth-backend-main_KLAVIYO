"""Add Column to PbInvoice

Revision ID: a02c1042702c
Revises: 339177866f79
Create Date: 2024-10-25 17:03:21.964810

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a02c1042702c'
down_revision = '339177866f79'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_invoices', sa.Column('client_record_id', sa.String(length=24), sa.ForeignKey('client_record.id'), nullable=True))


def downgrade():
    pass
