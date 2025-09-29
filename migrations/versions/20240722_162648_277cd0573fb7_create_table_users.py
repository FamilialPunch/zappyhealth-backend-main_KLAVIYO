"""Create Table Users

Revision ID: 277cd0573fb7
Revises: c86a95dd6b87
Create Date: 2024-07-22 16:26:48.968393

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime 


# revision identifiers, used by Alembic.
revision = '277cd0573fb7'
down_revision = 'c86a95dd6b87'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'user',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('user_name', sa.String(50), nullable=False, unique=True),
        sa.Column('first_name', sa.String(50), nullable=False),
        sa.Column('last_name', sa.String(50), nullable=False),
        sa.Column('email', sa.String(100), nullable=False, unique=True),
        sa.Column('password', sa.String(255), nullable=False),
        sa.Column('phone_number', sa.String(20), nullable=True),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )


def downgrade():
    op.drop_table('user')