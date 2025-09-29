"""Create Table KnowledgeBases

Revision ID: 412e020b9afd
Revises: 9d7a973b6a3d
Create Date: 2024-07-23 11:42:28.895178

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime


# revision identifiers, used by Alembic.
revision = '412e020b9afd'
down_revision = '9d7a973b6a3d'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'knowledge_base',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('question', sa.Text, nullable=False),
        sa.Column('answer', sa.Text, nullable=False),
        sa.Column('category_id', UUID(as_uuid=True), sa.ForeignKey('category.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )

def downgrade():
    op.drop_table('knowledge_base')