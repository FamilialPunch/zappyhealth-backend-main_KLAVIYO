"""Update discount-dict type in IC

Revision ID: b25f30af8c62
Revises: 540779cda387
Create Date: 2025-01-27 18:15:20.584753

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b25f30af8c62'
down_revision = '540779cda387'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column('form_requests','discount_dict',existing_type=sa.dialects.postgresql.JSONB,nullable=True)

def downgrade():
    pass
