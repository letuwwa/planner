"""Add skills and the order of tasks"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "task",
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
    )
    op.execute("UPDATE task SET position = id")
    op.create_table(
        "skill",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column(
            "task_id",
            sa.Integer(),
            sa.ForeignKey("task.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    op.create_index("ix_skill_task_id", "skill", ["task_id"])


def downgrade() -> None:
    op.drop_table("skill")
    op.drop_column("task", "position")
