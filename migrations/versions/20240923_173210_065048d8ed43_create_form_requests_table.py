"""Create form_requests table

Revision ID: 065048d8ed43
Revises: 301acf411470
Create Date: 2024-09-23 17:32:10.242155

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from datetime import datetime


# revision identifiers, used by Alembic.
revision = '065048d8ed43'
down_revision = '301acf411470'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'form_requests',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('form_request_id', sa.String(), unique=True, nullable=False),
        sa.Column('form_id', sa.String(), nullable=False),
        sa.Column('form_request_data', JSONB, nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('approved', sa.Boolean(), nullable=True, default=False),
        sa.Column('created_at', sa.DateTime, default=datetime.utcnow, nullable=False),
        sa.Column('completed_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )
    

def downgrade():
    op.drop_table('form_requests')