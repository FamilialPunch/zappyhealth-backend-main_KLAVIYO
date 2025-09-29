"""Update DataType in LastVialUsed

Revision ID: 35b100eb032f
Revises: 169fc10db416
Create Date: 2024-08-21 12:55:57.673713

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '35b100eb032f'
down_revision = '169fc10db416'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('check_in', 'last_vial_used',
               existing_type=sa.Float(),
               type_=sa.String(length=100),
               existing_nullable=False)


def downgrade():
    op.alter_column('check_in', 'last_vial_used',
               existing_type=sa.String(length=100),
               type_=sa.Float(),
               existing_nullable=False)