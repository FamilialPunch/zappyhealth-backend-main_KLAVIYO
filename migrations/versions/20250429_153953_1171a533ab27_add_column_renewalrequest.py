"""Add Column RenewalRequest

Revision ID: 1171a533ab27
Revises: c0bdc0603759
Create Date: 2025-04-29 15:39:53.578484

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1171a533ab27'
down_revision = 'c0bdc0603759'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('renewal_requests', sa.Column('message_to_patient', sa.Text(), nullable=True))
    op.add_column('renewal_requests', sa.Column('session_note_id', sa.String(32), nullable=True))

def downgrade():
    op.drop_column('renewal_requests', 'message_to_patient')
    op.drop_column('renewal_requests', 'session_note_id')