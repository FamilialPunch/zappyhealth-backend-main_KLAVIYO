"""create_questionnaire_question_table

Revision ID: 1fcaae93d80a
Revises: d260329f6df8
Create Date: 2024-06-24 17:40:55.427801

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from datetime import datetime 


# revision identifiers, used by Alembic.
revision = '1fcaae93d80a'
down_revision = 'd260329f6df8'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'questionnaire_question',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('questionnaire_id', UUID(as_uuid=True), sa.ForeignKey('questionnaire.id'), nullable=False),
        sa.Column('question', sa.Text(), nullable=False),
        sa.Column('options', JSONB, nullable=True),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )


def downgrade():
    op.drop_table('questionnaire_question')