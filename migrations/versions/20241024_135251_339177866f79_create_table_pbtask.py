"""Create Table PbTask

Revision ID: 339177866f79
Revises: c70b06c6cc02
Create Date: 2024-10-24 13:52:51.187847

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision = '339177866f79'
down_revision = 'c70b06c6cc02'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pb_tasks',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('pb_task_id', sa.String(24), nullable=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True),
        sa.Column('client_record_id', sa.String(length=24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('date_created', sa.DateTime(), nullable=True),
        sa.Column('due_date', sa.DateTime(), nullable=True),
        sa.Column('duration', sa.Integer(), nullable=True),
        sa.Column('completed', sa.Boolean(), nullable=True),
        sa.Column('past_due', sa.Boolean(), nullable=True),
        sa.Column('all_day', sa.Boolean(), nullable=True),
        sa.Column('reminder_type', sa.String(length=24), nullable=True),
        sa.Column('priority', sa.String(length=24), nullable=True),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('task_meta_data', JSONB, nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

def downgrade():
    pass
