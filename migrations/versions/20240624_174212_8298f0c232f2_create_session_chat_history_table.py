"""create_session_chat_history_table

Revision ID: 8298f0c232f2
Revises: 1fcaae93d80a
Create Date: 2024-06-24 17:42:12.720958

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from datetime import datetime 


# revision identifiers, used by Alembic.
revision = '8298f0c232f2'
down_revision = '1fcaae93d80a'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'session_chat_history',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('session_id', UUID(as_uuid=True), sa.ForeignKey('session.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('value', JSONB, nullable=True),
        sa.Column('questionnaire_question_id', UUID(as_uuid=True), sa.ForeignKey('questionnaire_question.id'), nullable=True),
        sa.ForeignKeyConstraint(['session_id'], ['session.id'], ondelete='CASCADE'),  # Ensure 'CASCADE' behavior on delete
        sa.UniqueConstraint('questionnaire_question_id')  # Ensure uniqueness of questionnaire_question_id
    )

def downgrade():
    op.drop_table('session_chat_history')
