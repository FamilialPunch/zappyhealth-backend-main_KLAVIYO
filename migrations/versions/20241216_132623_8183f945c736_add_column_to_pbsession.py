"""Add Column to PbSession

Revision ID: 8183f945c736
Revises: 5bf322ab3eb4
Create Date: 2024-12-16 13:26:23.632983

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision = '8183f945c736'
down_revision = '5bf322ab3eb4'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('pb_sessions', sa.Column('virtual_follow_up_id', UUID(as_uuid=True), sa.ForeignKey('virtual_follow_ups.id'), nullable=True))
    op.add_column('pb_sessions', sa.Column('pb_invoice_id', UUID(as_uuid=True), sa.ForeignKey('pb_invoices.id'), nullable=True))
    op.add_column('pb_sessions', sa.Column('form_request_id', UUID(as_uuid=True), sa.ForeignKey('form_requests.id'), nullable=True))
    op.drop_column('virtual_follow_ups', 'pb_session_id')
    op.drop_column('form_requests', 'pb_session_id')

def downgrade():
    op.drop_column('pb_sessions', 'virtual_follow_up_id')
    op.drop_column('pb_sessions', 'pb_invoice_id')
    op.drop_column('pb_sessions', 'form_request_id')