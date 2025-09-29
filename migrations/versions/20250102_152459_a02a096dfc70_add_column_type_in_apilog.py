"""Add Column Type in ApiLog

Revision ID: a02a096dfc70
Revises: fbd645b164af
Create Date: 2025-01-02 15:24:59.130623

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a02a096dfc70'
down_revision = 'fbd645b164af'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('api_logs', sa.Column('log_type', sa.String(60), nullable=True))

def downgrade():
    pass
