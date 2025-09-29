"""Added Column phone number in ClientReocrd

Revision ID: e28609a7de9d
Revises: 763494aaa7d1
Create Date: 2025-02-14 11:05:38.999459

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e28609a7de9d'
down_revision = '763494aaa7d1'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('phone_number_kc', sa.String(20), nullable = True))


def downgrade():
    op.drop_column('client_record', 'phone_number_kc')
