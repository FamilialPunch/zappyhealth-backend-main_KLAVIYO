"""create_session_table

Revision ID: 963c12d92bf9
Revises: 827d63f8e576
Create Date: 2024-06-20 12:49:48.567057

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = '963c12d92bf9'
down_revision = '827d63f8e576'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'session',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False),
        sa.Column('valid_till', sa.DateTime, nullable=False),
        sa.Column('session_name', sa.String(100), nullable=False),
    )


def downgrade():
    op.drop_table('session')