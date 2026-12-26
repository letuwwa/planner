"""Add the order of skills"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "skill",
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
    )
    op.execute("UPDATE skill SET position = id")


def downgrade() -> None:
    raise NotImplementedError
