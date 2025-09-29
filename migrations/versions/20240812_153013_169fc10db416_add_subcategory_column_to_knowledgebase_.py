"""Add SubCategory Column to KnowledgeBase Table

Revision ID: 169fc10db416
Revises: d47d9c586ae4
Create Date: 2024-08-12 15:30:13.773948

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '169fc10db416'
down_revision = 'd47d9c586ae4'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('knowledge_base', sa.Column('sub_category', sa.String(100), nullable=True))

def downgrade():
    op.drop_column('knowledge_base', 'sub_category')
