"""Add Columns to FormRequest and VitualFollowUp

Revision ID: 8efa1f1678d2
Revises: 514028d4082f
Create Date: 2024-12-11 13:32:45.539410

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8efa1f1678d2'
down_revision = '514028d4082f'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('session_note_id', sa.String(32), nullable=True))
    op.add_column('form_requests', sa.Column('has_session_note', sa.Boolean(), default=False))
    op.add_column('form_requests', sa.Column('order_note_id', sa.String(32), nullable=True))
    op.add_column('form_requests', sa.Column('has_order_note', sa.Boolean(), default=False))
    op.add_column('virtual_follow_ups', sa.Column('session_note_id', sa.String(32), nullable=True))
    op.add_column('virtual_follow_ups', sa.Column('has_session_note', sa.Boolean(), default=False))

def downgrade():
    pass
