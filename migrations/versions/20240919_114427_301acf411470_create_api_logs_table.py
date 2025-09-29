"""Create api_logs table

Revision ID: 301acf411470
Revises: d0c6e947183e
Create Date: 2024-09-19 11:44:27.082079

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from datetime import datetime


# revision identifiers, used by Alembic.
revision = '301acf411470'
down_revision = 'd0c6e947183e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'api_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('path', sa.String(), nullable=False),
        sa.Column('method', sa.String(), nullable=False),
        sa.Column('request_data', JSONB, nullable=True),
        sa.Column('status', sa.Integer(), nullable=True),
        sa.Column('response_data', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime, default=datetime.utcnow, nullable=False),
    )

def downgrade():
    op.drop_table('api_logs')