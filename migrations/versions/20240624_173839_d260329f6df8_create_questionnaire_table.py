"""create_questionnaire_table

Revision ID: d260329f6df8
Revises: 963c12d92bf9
Create Date: 2024-06-24 17:38:39.181667

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime 


# revision identifiers, used by Alembic.
revision = 'd260329f6df8'
down_revision = '963c12d92bf9'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'questionnaire',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), default=datetime.utcnow, nullable=False),
        sa.Column('updated_at', sa.DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    )


def downgrade():
    op.drop_table('questionnaire')
