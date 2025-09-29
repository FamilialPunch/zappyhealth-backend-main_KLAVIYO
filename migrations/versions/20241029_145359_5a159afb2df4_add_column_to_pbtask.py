"""Add Column to PbTask

Revision ID: 5a159afb2df4
Revises: a02c1042702c
Create Date: 2024-10-29 14:53:59.766842

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5a159afb2df4'
down_revision = 'a02c1042702c'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_tasks', sa.Column('message', sa.Text(), nullable=True))


def downgrade():
    pass
