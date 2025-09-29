"""Create Ai Prompt Table

Revision ID: 5b721341ff82
Revises: 065048d8ed43
Create Date: 2024-09-24 11:32:24.673227

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '5b721341ff82'
down_revision = '065048d8ed43'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'ai_prompts',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('model', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime, default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )
    

def downgrade():
    op.drop_table('ai_prompts')