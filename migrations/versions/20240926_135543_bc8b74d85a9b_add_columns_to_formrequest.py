"""Add Columns to FormRequest

Revision ID: bc8b74d85a9b
Revises: dcdd9f4fa3ca
Create Date: 2024-09-26 13:55:43.264536

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bc8b74d85a9b'
down_revision = 'dcdd9f4fa3ca'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('send_review', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('form_requests', sa.Column('submit', sa.Boolean(), nullable=True, server_default=sa.false()))
    op.add_column('form_requests', sa.Column('medication', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('dose', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('current_medication', sa.String(300), nullable=True))
    op.add_column('form_requests', sa.Column('weight', sa.String(50), nullable=True))
    op.add_column('form_requests', sa.Column('satisfaction', sa.String(), nullable=True))
    op.add_column('form_requests', sa.Column('appetite_suppression', sa.String(50), nullable=True))
    op.add_column('form_requests', sa.Column('side_effects', sa.String(), nullable=True))
    op.add_column('form_requests', sa.Column('pt_notes', sa.Text(), nullable=True))
    op.drop_column('form_requests', 'approved')

def downgrade():
    pass
