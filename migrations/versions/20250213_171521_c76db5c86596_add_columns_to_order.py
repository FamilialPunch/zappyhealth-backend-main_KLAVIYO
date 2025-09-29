"""Add Columns To Order

Revision ID: c76db5c86596
Revises: af988c92c01b
Create Date: 2025-02-13 17:15:21.939281

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c76db5c86596'
down_revision = 'af988c92c01b'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('sended_to_pharmacy_by_user_id', sa.UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))
    op.add_column('order', sa.Column('sended_to_pharmacy_at', sa.DateTime(), nullable=True))

def downgrade():
    pass
