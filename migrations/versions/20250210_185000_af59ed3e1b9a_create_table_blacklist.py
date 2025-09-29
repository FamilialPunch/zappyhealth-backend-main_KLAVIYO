"""Create Table Blacklist

Revision ID: af59ed3e1b9a
Revises: 6a0133ded143
Create Date: 2025-02-10 18:50:00.327216

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from datetime import datetime

# revision identifiers, used by Alembic.
revision = 'af59ed3e1b9a'
down_revision = '6a0133ded143'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'blacklists',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('value', sa.String(length=255), unique=True, nullable=True),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('address', JSONB, nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )

def downgrade():
    op.drop_table('blacklists')