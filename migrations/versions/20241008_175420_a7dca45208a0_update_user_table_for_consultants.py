"""Update user table for consultants

Revision ID: a7dca45208a0
Revises: 6f2900af41bd
Create Date: 2024-10-08 17:54:20.100466

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID


# revision identifiers, used by Alembic.
revision = 'a7dca45208a0'
down_revision = '6f2900af41bd'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('user', sa.Column('activation_status', sa.String(100), nullable=True))
    op.add_column('user', sa.Column('pb_consultant_id', sa.String(100), unique=True, nullable=True))
    op.add_column('user', sa.Column('role', sa.String(100), nullable=True))
    op.add_column('user', sa.Column('is_owner', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('user', sa.Column('is_practitioner', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('user', sa.Column('is_assistant', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('form_requests', sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))

def downgrade():
   pass
