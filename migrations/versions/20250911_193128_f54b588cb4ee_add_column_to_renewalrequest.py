"""Add Column To RenewalRequest

Revision ID: f54b588cb4ee
Revises: baa306e20e4d
Create Date: 2025-09-11 19:31:28.044855

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f54b588cb4ee'
down_revision = 'baa306e20e4d'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'renewal_requests',
        sa.Column('creator', sa.String(255), nullable=True)
    )
    op.execute("UPDATE renewal_requests SET creator = 'Provider' WHERE creator IS NULL")

def downgrade():
    op.drop_column('renewal_requests', 'creator')
