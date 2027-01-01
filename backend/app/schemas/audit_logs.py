from datetime import datetime

from pydantic import BaseModel

from app.services.audit_logs import AuditedEntity


class ChangedValueOut(BaseModel):
    old: str | None
    new: str | None


class AuditLogOut(BaseModel):
    id: int
    created_at: datetime
    username: str | None
    display_name: str | None
    session_id: int | None
    device_label: str | None
    ip_address: str | None
    entity_type: AuditedEntity
    message: str
    changes: dict[str, ChangedValueOut]


class AuditLogListOut(BaseModel):
    items: list[AuditLogOut]
    total: int
