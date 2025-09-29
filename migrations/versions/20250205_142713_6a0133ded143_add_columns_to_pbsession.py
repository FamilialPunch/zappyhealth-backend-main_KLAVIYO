"""Add Columns To PbSession

Revision ID: 6a0133ded143
Revises: 700f5f8d221a
Create Date: 2025-02-05 14:27:13.761462

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6a0133ded143'
down_revision = '700f5f8d221a'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'pb_sessions',
        sa.Column(
            'other_medication_notification',
            sa.Boolean(),
            server_default=sa.text('false'),
            nullable=False
        )
    )

def downgrade():
    pass
