"""帳號不分大小寫

Revision ID: 7c41d9a2be05
Revises: 3e321fc1ea48
Create Date: 2026-12-29 22:50:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision: str = "7c41d9a2be05"
down_revision: str | None = "3e321fc1ea48"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("uq_users_username"), "users", type_="unique")
    op.create_index(
        "uq_users_username_lower", "users", [sa.literal_column("lower(username)")], unique=True
    )


def downgrade() -> None:
    op.drop_index("uq_users_username_lower", table_name="users")
    op.create_unique_constraint(op.f("uq_users_username"), "users", ["username"])
