"""操作紀錄加上裝置，並禁止修改和刪除

Revision ID: c8e04b7f6a19
Revises: a5d3f81c0b62
Create Date: 2027-01-01 15:50:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision: str = "c8e04b7f6a19"
down_revision: str | None = "a5d3f81c0b62"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("audit_logs", sa.Column("session_id", sa.BigInteger(), nullable=True))
    op.add_column("audit_logs", sa.Column("device_label", sa.Text(), nullable=True))
    op.add_column("audit_logs", sa.Column("ip_address", sa.Text(), nullable=True))
    op.create_foreign_key(
        op.f("fk_audit_logs_session_id_user_sessions"),
        "audit_logs",
        "user_sessions",
        ["session_id"],
        ["id"],
    )
    op.execute(
        """
        CREATE FUNCTION reject_audit_log_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is append-only';
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_logs_append_only
        BEFORE UPDATE OR DELETE OR TRUNCATE ON audit_logs
        FOR EACH STATEMENT EXECUTE FUNCTION reject_audit_log_change()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER audit_logs_append_only ON audit_logs")
    op.execute("DROP FUNCTION reject_audit_log_change()")
    op.drop_constraint(
        op.f("fk_audit_logs_session_id_user_sessions"), "audit_logs", type_="foreignkey"
    )
    op.drop_column("audit_logs", "ip_address")
    op.drop_column("audit_logs", "device_label")
    op.drop_column("audit_logs", "session_id")
