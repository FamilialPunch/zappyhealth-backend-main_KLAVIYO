"""Add column to Intent Table

Revision ID: acf54314b985
Revises: 8647700b3218
Create Date: 2024-07-25 11:51:06.388361

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


# revision identifiers, used by Alembic.
revision = 'acf54314b985'
down_revision = '8647700b3218'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('category', sa.Column('keywords', ARRAY(sa.String(50)), nullable=True))

def downgrade():
    op.drop_column('category', 'keywords')
