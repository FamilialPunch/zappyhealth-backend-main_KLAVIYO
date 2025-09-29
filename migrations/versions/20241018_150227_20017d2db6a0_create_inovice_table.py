"""Create Inovice Table

Revision ID: 20017d2db6a0
Revises: e6ebee5d1eae
Create Date: 2024-10-18 15:02:27.787696

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '20017d2db6a0'
down_revision = 'e6ebee5d1eae'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pb_invoices',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('form_request_id', UUID(as_uuid=True), sa.ForeignKey('form_requests.id'), nullable=True),
        sa.Column('pb_invoice_id', sa.String(24), nullable=True),
        sa.Column('status', sa.String(length=24), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

def downgrade():
    op.drop_table('pb_invoices')
