"""Add Columns to FormRequest

Revision ID: afec245fa20e
Revises: 6577d3c6e0c2
Create Date: 2024-10-01 11:59:58.713523

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'afec245fa20e'
down_revision = '6577d3c6e0c2'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('form_requests', sa.Column('service', sa.String(200), nullable=True))
    op.add_column('form_requests', sa.Column('completed', sa.Boolean(), nullable=True))
    op.alter_column('form_requests', 'completed_at',
                    existing_type=sa.DateTime(),
                    nullable=True)
    op.add_column('form_requests', sa.Column('status', sa.String(50), nullable=True))
    op.add_column('form_requests', sa.Column('message_to_patient', sa.Text(), nullable=True))

def downgrade():
    op.drop_column('form_requests', 'service')
    op.drop_column('form_requests', '')
    op.drop_column('form_requests', 'completed')
    op.alter_column('form_requests', 'completed_at',
                    existing_type=sa.DateTime(),
                    nullable=False)
    op.drop_column('form_requests', 'status')

