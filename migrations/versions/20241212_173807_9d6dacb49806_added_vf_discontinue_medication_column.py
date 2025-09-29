"""Added vf discontinue_medication column

Revision ID: 9d6dacb49806
Revises: 8efa1f1678d2
Create Date: 2024-12-12 17:38:07.540199

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9d6dacb49806'
down_revision = '8efa1f1678d2'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('discontinue_medication', sa.Boolean(), default=False))


def downgrade():
    pass