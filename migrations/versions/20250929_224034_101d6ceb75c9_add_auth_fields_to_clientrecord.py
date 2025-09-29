"""Add auth fields to ClientRecord

Revision ID: 101d6ceb75c9
Revises: 35a0b27a57a6
Create Date: 2025-09-29 22:40:34.570155

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '101d6ceb75c9'
down_revision = '35a0b27a57a6'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('client_record', sa.Column('password_hash', sa.String(length=255), nullable=True))
    op.add_column('client_record', sa.Column('email_confirmed', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('client_record', sa.Column('email_confirmation_token', sa.String(length=100), nullable=True))
    op.add_column('client_record', sa.Column('password_reset_token', sa.String(length=100), nullable=True))
    op.add_column('client_record', sa.Column('password_reset_expiry', sa.DateTime(), nullable=True))

def downgrade():
    op.drop_column('client_record', 'password_reset_expiry')
    op.drop_column('client_record', 'password_reset_token')
    op.drop_column('client_record', 'email_confirmation_token')
    op.drop_column('client_record', 'email_confirmed')
    op.drop_column('client_record', 'password_hash')