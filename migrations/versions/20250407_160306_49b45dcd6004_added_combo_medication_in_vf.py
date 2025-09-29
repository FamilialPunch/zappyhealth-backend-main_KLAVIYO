"""Added combo medication in vf

Revision ID: 49b45dcd6004
Revises: 49135679014d
Create Date: 2025-04-07 16:03:06.485748

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '49b45dcd6004'
down_revision = '49135679014d'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('combo_medication', sa.String(200), nullable=True))


def downgrade():
    op.drop_column('virtual_follow_ups', 'combo_medication')
