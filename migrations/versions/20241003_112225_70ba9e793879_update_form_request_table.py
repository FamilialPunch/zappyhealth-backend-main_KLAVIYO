"""Update form request table

Revision ID: 70ba9e793879
Revises: 10b6ad4e845f
Create Date: 2024-10-03 11:22:25.885967

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '70ba9e793879'
down_revision = '10b6ad4e845f'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('form_requests', sa.Column('ic_hpi', sa.Text(), nullable=True))
    op.add_column('form_requests', sa.Column('ic_pmh', sa.Text(), nullable=True))
    op.add_column('form_requests', sa.Column('ic_assessment_and_plan', sa.Text(), nullable=True))
    op.add_column('form_requests', sa.Column('vf_interval_history', sa.Text(), nullable=True))
    op.add_column('form_requests', sa.Column('vf_weight_loss_history', sa.Text(), nullable=True))
    op.add_column('form_requests', sa.Column('ai_processed', sa.Boolean(), nullable=True))
    op.drop_column('form_requests', 'summary')
    op.drop_column('form_requests', 'pt_notes')

def downgrade():
    pass
    