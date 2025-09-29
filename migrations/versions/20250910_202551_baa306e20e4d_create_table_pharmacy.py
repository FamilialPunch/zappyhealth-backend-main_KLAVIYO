"""Create table pharmacy

Revision ID: baa306e20e4d
Revises: 1f318aac3936
Create Date: 2025-09-10 20:25:51.340101

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, UUID


# revision identifiers, used by Alembic.
revision = 'baa306e20e4d'
down_revision = '1f318aac3936'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP TABLE IF EXISTS pharmacies CASCADE")
    op.create_table(
        'pharmacies',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('address', sa.String(500), nullable=True),
        sa.Column('is_active', sa.Boolean, default=True, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('states', ARRAY(sa.String()), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False)
    )

    op.add_column(
        'packages',
        sa.Column('pharmacy_id', UUID(as_uuid=True), sa.ForeignKey('pharmacies.id'), nullable=True)
    )
    op.add_column(
        'packages',
        sa.Column('service_type', sa.String(255), nullable=True)
    )

def downgrade():
    op.drop_column('packages', 'pharmacy_id')
    op.drop_table('pharmacies')