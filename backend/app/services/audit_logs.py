from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import AuditLog, User
from app.services.errors import InvalidInputError

SYSTEM_TIME_ZONE = ZoneInfo("Asia/Taipei")


class AuditedEntity(StrEnum):
    USERS = "users"
    USER_SESSIONS = "user_sessions"


@dataclass(frozen=True)
class RequestSource:
    device_label: str | None
    ip_address: str | None


@dataclass(frozen=True)
class AuditActor:
    """操作人與這次請求的來源。還沒登入時沒有操作人，只有來源。"""

    user_id: int | None
    session_id: int | None
    source: RequestSource


@dataclass(frozen=True)
class AuditLogFilters:
    search: str
    entity_type: AuditedEntity | None
    date_from: date | None
    date_to: date | None


def add_audit_log(
    db: Session,
    actor: AuditActor | None,
    entity_type: AuditedEntity,
    entity_id: int | None,
    message: str,
    changes: dict[str, object] | None = None,
) -> None:
    log = AuditLog(entity_type=entity_type, entity_id=entity_id, message=message, changes=changes)
    if actor is not None:
        log.user_id = actor.user_id
        log.session_id = actor.session_id
        log.device_label = actor.source.device_label
        log.ip_address = actor.source.ip_address
    db.add(log)


def list_audit_logs(
    db: Session, filters: AuditLogFilters, *, page: int, page_size: int
) -> tuple[Sequence[tuple[AuditLog, User | None]], int]:
    if filters.date_from and filters.date_to and filters.date_from > filters.date_to:
        raise InvalidInputError("date_range_invalid", "開始日期不能晚於結束日期", "date_from")
    conditions = []
    if filters.search:
        conditions.append(
            or_(
                *(
                    column.icontains(filters.search, autoescape=True)
                    for column in (
                        AuditLog.message,
                        AuditLog.ip_address,
                        User.username,
                        User.display_name,
                    )
                )
            )
        )
    if filters.entity_type is not None:
        conditions.append(AuditLog.entity_type == filters.entity_type)
    if filters.date_from is not None:
        conditions.append(AuditLog.created_at >= _start_of_day(filters.date_from))
    if filters.date_to is not None:
        conditions.append(AuditLog.created_at < _start_of_day(filters.date_to + timedelta(days=1)))

    logs = select(AuditLog, User).outerjoin(User, User.id == AuditLog.user_id).where(*conditions)
    total = db.scalar(select(func.count()).select_from(logs.subquery())) or 0
    rows = db.execute(
        logs.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    return [(log, user) for log, user in rows], total


def _start_of_day(day: date) -> datetime:
    return datetime.combine(day, time.min, SYSTEM_TIME_ZONE)
