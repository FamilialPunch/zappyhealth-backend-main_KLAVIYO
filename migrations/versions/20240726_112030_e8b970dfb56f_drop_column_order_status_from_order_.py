"""Drop column order_status from Order Table

Revision ID: e8b970dfb56f
Revises: acf54314b985
Create Date: 2024-07-26 11:20:30.328482

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e8b970dfb56f'
down_revision = 'acf54314b985'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column('order', 'order_status')


def downgrade():
    pass
