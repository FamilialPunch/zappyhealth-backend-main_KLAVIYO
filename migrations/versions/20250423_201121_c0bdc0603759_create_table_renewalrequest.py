"""Create Table RenewalRequest

Revision ID: c0bdc0603759
Revises: a707b4a9ed73
Create Date: 2025-04-23 20:11:21.651217

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision = 'c0bdc0603759'
down_revision = 'a707b4a9ed73'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('pb_invoices', sa.Column('system_generated', sa.Boolean(), server_default=sa.text('False'))) 
    op.create_table(
        'renewal_requests',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('client_record_id', sa.String(length=24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('pb_invoice_id', UUID(as_uuid=True), sa.ForeignKey('pb_invoices.id'), nullable=True),
        sa.Column('order_id', UUID(as_uuid=True), sa.ForeignKey('order.id'), nullable=True),
        sa.Column('package_id', UUID(as_uuid=True), sa.ForeignKey('packages.id'), nullable=True),
        sa.Column('created_by_user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='pending'),
        sa.Column('dose', sa.Float()),
        sa.Column('client_package_id', sa.String(length=50)),
        sa.Column('payment_plan_id', sa.String(length=50)),
        sa.Column('session_series_id', sa.String(length=50)),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()'))
    )

def downgrade():
    op.drop_table('renewal_requests')