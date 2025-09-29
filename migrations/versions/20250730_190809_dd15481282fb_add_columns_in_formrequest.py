"""Add Columns In FormRequest

Revision ID: dd15481282fb
Revises: 679a0148c4ca
Create Date: 2025-07-30 19:08:09.898393

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dd15481282fb'
down_revision = '679a0148c4ca'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('zepbound_dose', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('wegovy_dose', sa.String(200), nullable=True))


def downgrade():
    pass