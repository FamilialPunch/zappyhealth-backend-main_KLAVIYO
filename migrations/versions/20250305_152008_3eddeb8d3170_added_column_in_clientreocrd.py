"""Added Column in  ClientReocrd

Revision ID: 3eddeb8d3170
Revises: 5889f188ea0b
Create Date: 2025-03-05 15:20:08.410547

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3eddeb8d3170'
down_revision = '5889f188ea0b'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('stripe_verification', sa.Boolean(), default=False))
    op.add_column('client_record', sa.Column('stripe_id', sa.String(200), nullable=True))
    op.add_column('client_record', sa.Column('stripe_client_secret', sa.String(200), nullable=True))


def downgrade():
    pass
