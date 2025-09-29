"""Create CrispSession table

Revision ID: e1e961e0720c
Revises: 68aa49442376
Create Date: 2024-07-12 10:55:41.008559

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = 'e1e961e0720c'
down_revision = '8298f0c232f2'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'crisp_session',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False, default=sa.text('uuid_generate_v4()')),
        sa.Column('crisp_session_id', sa.String(), unique=True, nullable=True),
        sa.Column('client_record_id', sa.String(24), sa.ForeignKey('client_record.id'), nullable=True),
        sa.Column('verified', sa.Boolean(), nullable=True, default=False),
        sa.Column('assigned_to_bot', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('valid_till', sa.DateTime(), nullable=False)
    )

def downgrade():
    op.drop_table('crisp_session')