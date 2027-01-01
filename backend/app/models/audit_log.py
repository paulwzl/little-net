from sqlalchemy import BigInteger, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.columns import CreatedAtMixin, IdMixin


class AuditLog(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "audit_logs"

    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"))
    session_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user_sessions.id"))
    device_label: Mapped[str | None] = mapped_column(Text)
    ip_address: Mapped[str | None] = mapped_column(Text)
    entity_type: Mapped[str] = mapped_column(Text)
    entity_id: Mapped[int | None] = mapped_column(BigInteger)
    message: Mapped[str] = mapped_column(Text)
    changes: Mapped[dict[str, object] | None] = mapped_column(JSONB(none_as_null=True))
