"""Add Columns To Package

Revision ID: 8ae562baf97e
Revises: f9a03a20b14a
Create Date: 2025-03-12 15:42:15.584920

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8ae562baf97e'
down_revision = 'f9a03a20b14a'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('packages', sa.Column('invoice_amount_boothwyn', sa.Float(), nullable=True))
    op.add_column('packages', sa.Column('invoice_amount_starter_boothwyn', sa.Float(), nullable=True))

def downgrade():
    pass