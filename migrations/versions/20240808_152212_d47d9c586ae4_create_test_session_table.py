"""Create Test Session Table

Revision ID: d47d9c586ae4
Revises: 24740da25602
Create Date: 2024-08-08 15:22:12.065676

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision = 'd47d9c586ae4'
down_revision = '24740da25602'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'test_session',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('verified', sa.Boolean(), nullable=True, default=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )

def downgrade():
    op.drop_table('test_session')