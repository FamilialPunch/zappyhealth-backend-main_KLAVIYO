"""Add Columns In Insurance

Revision ID: 9d9eeac380bd
Revises: dd15481282fb
Create Date: 2025-08-08 23:14:37.418477

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


# revision identifiers, used by Alembic.
revision = '9d9eeac380bd'
down_revision = 'dd15481282fb'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('client_record', sa.Column('insurance', sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()))
    op.add_column('client_record', sa.Column('insurance_tracking', JSONB, nullable=True))

def downgrade():
    op.drop_column('client_record', 'insurance')
    op.drop_column('client_record', 'insurance_tracking')