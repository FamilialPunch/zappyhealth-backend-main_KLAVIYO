"""Add Column Type in Orders

Revision ID: fbd645b164af
Revises: f1b8234bb6c1
Create Date: 2024-12-26 16:06:20.903889

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fbd645b164af'
down_revision = 'f1b8234bb6c1'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('order', 'vial_size', existing_nullable=False, nullable=True)

def downgrade():
    pass
