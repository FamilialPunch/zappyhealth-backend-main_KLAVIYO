"""Create Table for Email Logs

Revision ID: 6f2900af41bd
Revises: 70ba9e793879
Create Date: 2024-10-03 15:36:42.612583

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = '6f2900af41bd'
down_revision = '70ba9e793879'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('task_message', sa.Text(), nullable=True))
    op.add_column('order', sa.Column('order_created_email_sent', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('order', sa.Column('order_tracking_email_sent', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('client_record', sa.Column('go_high_level_id', sa.String(100), nullable=True))
    op.create_table(
        'email_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('order_id', UUID(as_uuid=True), sa.ForeignKey('order.id'), nullable=True),
        sa.Column('client_record_id', sa.String(length=24), sa.ForeignKey('client_record.id'), nullable=False),
        sa.Column('message_id', sa.String(length=255), nullable=True),
        sa.Column('template_id', sa.String(length=255), nullable=True),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=True),
        sa.Column('meta_data', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

def downgrade():
    op.drop_table('email_logs')