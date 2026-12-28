"""roles and managers of users, and the lock table for user changes

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-28

From specs/005-roles-access/data-model.md "Migration 0007" and research.md §1. Names and values
are written out here, so this migration never changes with the app.

MySQL saves every table change at once, so a migration that stops in the middle is NOT undone.
The steps are in an order in which nothing is lost before the last one: user_type is dropped only
when role is filled for every user. If it stops in the middle: restore the backup (quickstart
section 1) and run it again. The backend must be stopped.

The downgrade loses for good who was Sales Rep, Sales Manager or CEO, and every manager. It is
meant for the development database only.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Only the columns that are filled here. updated_at is not among them, so it does not change.
USERS = sa.table(
    "users",
    sa.column("user_type", sa.String(20)),
    sa.column("role", sa.String(20)),
)


def upgrade() -> None:
    # 1. The lock table with its one row.
    app_locks = op.create_table(
        "app_locks",
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("name", name=op.f("pk_app_locks")),
    )
    op.bulk_insert(app_locks, [{"name": "user_changes"}])

    # 2. The new columns; role may still be empty. No ON DELETE action: users are never deleted.
    op.add_column("users", sa.Column("role", sa.String(length=20), nullable=True))
    op.add_column("users", sa.Column("manager_id", sa.Integer(), nullable=True))
    op.create_index("ix_users_manager_id", "users", ["manager_id"], unique=False)
    op.create_foreign_key(
        "fk_users_manager_id_users", "users", "users", ["manager_id"], ["id"]
    )

    # 3. Administrators stay administrators. Everyone else becomes a Sales Rep without a manager,
    #    also with an unexpected old value: the fewest rights, never the most.
    op.execute(
        USERS.update().values(
            role=sa.case((USERS.c.user_type == "admin", "Administrator"), else_="Sales Rep")
        )
    )

    # 4. Every user has a role now.
    op.alter_column("users", "role", existing_type=sa.String(length=20), nullable=False)

    # 5. Last, because only this step takes something away.
    op.drop_column("users", "user_type")


def downgrade() -> None:
    # First bring user_type back and fill it; only then drop the new columns and the table.
    op.add_column("users", sa.Column("user_type", sa.String(length=20), nullable=True))
    op.execute(
        USERS.update().values(
            user_type=sa.case((USERS.c.role == "Administrator", "admin"), else_="standard")
        )
    )
    op.alter_column("users", "user_type", existing_type=sa.String(length=20), nullable=False)

    # MySQL needs the index as long as the foreign key exists.
    op.drop_constraint("fk_users_manager_id_users", "users", type_="foreignkey")
    op.drop_index("ix_users_manager_id", table_name="users")
    op.drop_column("users", "manager_id")
    op.drop_column("users", "role")
    op.drop_table("app_locks")
