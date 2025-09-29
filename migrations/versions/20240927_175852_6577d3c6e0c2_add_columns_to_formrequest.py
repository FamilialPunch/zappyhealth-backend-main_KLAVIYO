"""Add Columns to FormRequest

Revision ID: 6577d3c6e0c2
Revises: adce3e266a03
Create Date: 2024-09-27 17:58:52.006875

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6577d3c6e0c2'
down_revision = 'adce3e266a03'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('form_requests', 'appetite_suppression',
               existing_type=sa.String(length=50),
               type_=sa.String(),  # No length limitation or modify as needed
               existing_nullable=True)
    op.alter_column('form_requests', 'side_effects',
               existing_type=sa.String(length=50),
               type_=sa.String(),  # No length limitation or modify as needed
               existing_nullable=True)

def downgrade():
    pass
