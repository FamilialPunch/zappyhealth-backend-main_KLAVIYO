"""Update column type in order table

Revision ID: 49135679014d
Revises: b84ffa1bb516
Create Date: 2025-04-05 11:01:49.916252

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '49135679014d'
down_revision = 'b84ffa1bb516'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('order','units',existing_type=sa.Integer(),type_=sa.Float(),existing_nullable=True)


def downgrade():
    op.alter_column('order','units',existing_type=sa.Float(),type_=sa.Integer(),existing_nullable=True)
