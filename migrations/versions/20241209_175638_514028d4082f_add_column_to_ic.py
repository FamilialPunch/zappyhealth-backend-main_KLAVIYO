"""Add Column to IC

Revision ID: 514028d4082f
Revises: 6481064d0e32
Create Date: 2024-12-09 17:56:38.927783

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '514028d4082f'
down_revision = '6481064d0e32'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('preferred_dose', sa.String(200), nullable=True))

def downgrade():
    pass
