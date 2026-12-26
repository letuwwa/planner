"""Link tasks to skills, instead of skills to tasks"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The steps are in this order because dropping a table in SQLite also deletes or
    # unlinks the rows that refer to it. A task keeps only its first skill.
    op.execute(
        "CREATE TABLE link AS "
        "SELECT task_id, min(id) AS skill_id FROM skill GROUP BY task_id"
    )
    op.create_table(
        "new_skill",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
    )
    op.execute("INSERT INTO new_skill SELECT id, title FROM skill")
    op.drop_table("skill")
    op.rename_table("new_skill", "skill")
    op.create_table(
        "new_task",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "skill_id", sa.Integer(), sa.ForeignKey("skill.id", ondelete="SET NULL")
        ),
    )
    op.execute(
        "INSERT INTO new_task SELECT id, title, position, skill_id "
        "FROM task LEFT JOIN link ON link.task_id = task.id"
    )
    op.drop_table("task")
    op.rename_table("new_task", "task")
    op.drop_table("link")
    op.create_index("ix_task_skill_id", "task", ["skill_id"])


def downgrade() -> None:
    raise NotImplementedError
