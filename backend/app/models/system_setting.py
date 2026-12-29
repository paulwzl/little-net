from sqlalchemy import BigInteger, ForeignKey, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.columns import CreatedAtMixin, IdMixin, UpdatedAtMixin


class SystemSetting(IdMixin, CreatedAtMixin, UpdatedAtMixin, Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(Text, unique=True)
    value: Mapped[object] = mapped_column(JSONB(none_as_null=True), nullable=False)
    updated_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"))
    version: Mapped[int] = mapped_column(server_default=text("1"))

    __mapper_args__ = {"version_id_col": version}
