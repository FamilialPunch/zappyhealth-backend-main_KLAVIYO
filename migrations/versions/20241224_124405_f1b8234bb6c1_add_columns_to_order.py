"""Add Columns to Order

Revision ID: f1b8234bb6c1
Revises: ceeb013f8380
Create Date: 2024-12-24 12:44:05.175153

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f1b8234bb6c1'
down_revision = 'ceeb013f8380'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('order', sa.Column('goals', sa.String(60), nullable=True))
    op.add_column('order', sa.Column('order_note_id', sa.String(32), nullable=True))
    op.add_column('order', sa.Column('pb_session_id', sa.UUID(as_uuid=True), sa.ForeignKey('pb_sessions.id'), unique=True, nullable=True))
    op.add_column('order', sa.Column('form_request_id', sa.UUID(as_uuid=True), sa.ForeignKey('form_requests.id'), unique=True, nullable=True))


def downgrade():
    op.drop_column('order', 'pb_session_id')
    op.drop_column('order', 'form_request_id')
    op.drop_column('order', 'order_note_id')

