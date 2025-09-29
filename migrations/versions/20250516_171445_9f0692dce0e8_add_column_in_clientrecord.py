"""Add Column In ClientRecord

Revision ID: 9f0692dce0e8
Revises: 04eef9f175e8
Create Date: 2025-05-16 17:14:45.240851

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '9f0692dce0e8'
down_revision = '04eef9f175e8'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('client_record', sa.Column('followup_email_enabled', sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()))
    op.add_column('client_record', sa.Column('followup_email_disabled_by_user_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('client_record', sa.Column('followup_email_disabled_at', sa.DateTime(), nullable=True))

def downgrade():
    op.drop_column('client_record', 'followup_email_disabled_at')
    op.drop_column('client_record', 'followup_email_disabled_by_user_id')
    op.drop_column('client_record', 'followup_email_enabled')