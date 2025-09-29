"""Update Columns in Order and other tables

Revision ID: 8647700b3218
Revises: 315864e1ecb1
Create Date: 2024-07-24 17:30:05.086577

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8647700b3218'
down_revision = '315864e1ecb1'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('medication_type', sa.String(100), nullable=True))
    op.alter_column('intent', 'question',
               existing_type=sa.String(length=50),
               type_=sa.Text(),
               existing_nullable=False)

def downgrade():
    op.drop_column('order', 'medication_type')
    op.alter_column('intent', 'question',
               existing_type=sa.Text(),
               type_=sa.String(length=50),
               existing_nullable=False)