"""Added soft delete column in order

Revision ID: b84ffa1bb516
Revises: 260872ab2edb
Create Date: 2025-03-20 13:33:08.622296

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b84ffa1bb516'
down_revision = '260872ab2edb'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('order', sa.Column('is_deleted', sa.Boolean(), default=False))
    op.add_column('order', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('order', sa.Column('order_deleted_by_user_id', sa.UUID(as_uuid=True), sa.ForeignKey('user.id'), nullable=True))


def downgrade():
    op.drop_column('order', 'is_deleted')
    op.drop_column('order', 'deleted_at')
    op.drop_column('order', 'order_deleted_by_user_id')
