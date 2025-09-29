"""Add Column to Form and Virtual

Revision ID: a5f0680f3077
Revises: f9e7ed8d5e6e
Create Date: 2024-11-26 17:21:38.444305

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a5f0680f3077'
down_revision = 'f9e7ed8d5e6e'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('trustpilot_status', sa.String(200), nullable=True, default='Pending'))
    op.add_column('virtual_follow_ups', sa.Column('trustpilot_status', sa.String(200), nullable=True, default='Pending'))

def downgrade():
    op.drop_column('form_requests', 'trustpilot_status')
    op.drop_column('virtual_follow_ups', 'trustpilot_status')
