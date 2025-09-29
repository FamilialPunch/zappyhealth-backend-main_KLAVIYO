"""Add Column to Order and Client Table

Revision ID: d358efb13366
Revises: e8b970dfb56f
Create Date: 2024-07-30 12:21:30.924416

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB


# revision identifiers, used by Alembic.
revision = 'd358efb13366'
down_revision = 'e8b970dfb56f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('profile', JSONB, nullable=True))
    op.add_column('order', sa.Column('units', sa.Integer(), nullable=True, server_default='0'))
    op.drop_column('client_record', 'secondary_contacts')
    op.drop_column('client_record', 'emergency_contacts')
    op.drop_column('client_record', 'healthcare_providers')

def downgrade():
    op.drop_column('client_record', 'profile')
    op.drop_column('order', 'units')
    op.add_column('client_record', sa.Column('secondary_contacts', sa.JSON(), nullable=True))
    op.add_column('client_record', sa.Column('emergency_contacts', sa.JSON(), nullable=True))
    op.add_column('client_record', sa.Column('healthcare_providers', sa.JSON(), nullable=True))