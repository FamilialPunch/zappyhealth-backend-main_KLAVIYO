"""Added_send_to_pharmacy_button_column

Revision ID: 763494aaa7d1
Revises: c76db5c86596
Create Date: 2025-02-13 22:12:59.008713

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '763494aaa7d1'
down_revision = 'c76db5c86596'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('send_to_pharmacy_button', sa.Boolean(), default=False))


def downgrade():
    op.drop_column('order', 'send_to_pharmacy_button')
