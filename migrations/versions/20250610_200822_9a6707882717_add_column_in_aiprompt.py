"""Add Column In AiPrompt

Revision ID: 9a6707882717
Revises: 03c8a1e3c78c
Create Date: 2025-06-10 20:08:22.419081

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9a6707882717'
down_revision = '03c8a1e3c78c'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('ai_prompts', sa.Column('pb_form_id', sa.String(32), nullable=True))

def downgrade():
    op.drop_column('ai_prompts', 'pb_form_id')