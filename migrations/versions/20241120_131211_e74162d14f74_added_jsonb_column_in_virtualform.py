"""Added jsonb column in virtualform

Revision ID: e74162d14f74
Revises: c655c66eff36
Create Date: 2024-11-20 13:12:11.798472

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


# revision identifiers, used by Alembic.
revision = 'e74162d14f74'
down_revision = 'c655c66eff36'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('virtual_follow_ups', sa.Column('new_medication', sa.String(300), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('new_dose', sa.String(300), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('new_plan', sa.String(500), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('new_goals', sa.String(300), nullable=True))

def downgrade():
    pass