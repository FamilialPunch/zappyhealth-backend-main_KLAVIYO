"""Create Table KnowledgeBaseApprovals

Revision ID: be2c94b4763f
Revises: 412e020b9afd
Create Date: 2024-07-23 11:42:41.621370

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'be2c94b4763f'
down_revision = '412e020b9afd'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'knowledge_base_approval',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('question', sa.Text, nullable=False),
        sa.Column('answer', sa.Text, nullable=False),
        sa.Column('approved', sa.Boolean(), nullable=False, default=False),
        sa.Column('category_id', UUID(as_uuid=True), sa.ForeignKey('category.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )

def downgrade():
    op.drop_table('knowledge_base_approval')