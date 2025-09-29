"""Add Columns to FormRequest

Revision ID: adce3e266a03
Revises: bc8b74d85a9b
Create Date: 2024-09-27 15:12:38.827719

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'adce3e266a03'
down_revision = 'bc8b74d85a9b'
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns for 'preferred_medications' and 'preferred_plan'
    op.add_column('form_requests', sa.Column('preferred_medications', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('preferred_plan', sa.String(200), nullable=True))

    # Alter 'weight' column to remove length limitation
    op.alter_column('form_requests', 'weight',
               existing_type=sa.String(length=50),
               type_=sa.String(),  # No length limitation or modify as needed
               existing_nullable=True)


def downgrade():
    # Remove the added 'preferred_medications' and 'preferred_plan' columns
    op.drop_column('form_requests', 'preferred_medications')
    op.drop_column('form_requests', 'preferred_plan')

    # Revert 'weight' column back to 50-character length
    op.alter_column('form_requests', 'weight',
               existing_type=sa.String(),
               type_=sa.String(length=50),
               existing_nullable=True)
