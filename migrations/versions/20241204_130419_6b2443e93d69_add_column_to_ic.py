"""Add Column to IC

Revision ID: 6b2443e93d69
Revises: ce93fe0a7402
Create Date: 2024-12-04 13:04:19.348328

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6b2443e93d69'
down_revision = 'ce93fe0a7402'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('form_requests', sa.Column('has_sessions', sa.Boolean(), default=False))
    op.add_column('form_requests', sa.Column('has_package', sa.Boolean(), default=False))
    op.add_column('form_requests', sa.Column('has_pp', sa.Boolean(), default=False))
    op.add_column('form_requests', sa.Column('has_order', sa.Boolean(), default=False))

def downgrade():
    pass
