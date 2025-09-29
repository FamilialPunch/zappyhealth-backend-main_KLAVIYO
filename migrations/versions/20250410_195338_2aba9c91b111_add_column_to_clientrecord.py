"""Add Column To ClientRecord

Revision ID: 2aba9c91b111
Revises: 49b45dcd6004
Create Date: 2025-04-10 19:53:38.915783

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2aba9c91b111'
down_revision = '49b45dcd6004'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'client_record',
        sa.Column('verification_email_count', sa.Integer(), server_default='0')
    )
    op.add_column('client_record', sa.Column('marked_verified_at', sa.DateTime(), nullable=True))
    op.add_column('client_record', sa.Column('marked_verified_by_user_id', sa.UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))

def downgrade():
    op.drop_column('client_record', 'verification_email_count')
    op.drop_column('client_record', 'marked_verified_at')
    op.drop_column('client_record', 'marked_verified_by_user_id')
