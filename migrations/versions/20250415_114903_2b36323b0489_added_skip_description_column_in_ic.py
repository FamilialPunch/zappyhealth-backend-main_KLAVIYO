"""Added skip description column in ic

Revision ID: 2b36323b0489
Revises: 875f01c9df46
Create Date: 2025-04-15 11:49:03.345489

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2b36323b0489'
down_revision = '875f01c9df46'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('skip_description', sa.String(200), nullable=True))


def downgrade():
    op.drop_column('form_requests', 'skip_description')
