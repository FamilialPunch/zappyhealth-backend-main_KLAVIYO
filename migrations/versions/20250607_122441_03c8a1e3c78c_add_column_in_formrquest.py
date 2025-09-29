"""Add Column In FormRquest

Revision ID: 03c8a1e3c78c
Revises: 8082681c7b84
Create Date: 2025-06-07 12:24:41.639437

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '03c8a1e3c78c'
down_revision = '8082681c7b84'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('insurance', sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()))
    op.add_column('packages', sa.Column('insurance', sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()))


def downgrade():
    op.drop_column('form_requests', 'insurance')
    op.drop_column('packages', 'insurance')
