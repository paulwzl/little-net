"""臨時密碼的期限

Revision ID: a5d3f81c0b62
Revises: 7c41d9a2be05
Create Date: 2027-01-01 01:30:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision: str = "a5d3f81c0b62"
down_revision: str | None = "7c41d9a2be05"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("temporary_password_expires_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "temporary_password_expires_at")
