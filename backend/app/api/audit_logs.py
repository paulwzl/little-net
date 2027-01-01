from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import AdminLogin, DbSession
from app.schemas.audit_logs import AuditLogListOut, AuditLogOut
from app.schemas.common import PageNumber, PageSize, SearchText
from app.schemas.errors import ErrorOut
from app.services import audit_logs
from app.services.audit_logs import AuditedEntity, AuditLogFilters

router = APIRouter(
    prefix="/audit-logs",
    tags=["操作紀錄"],
    responses={
        code: {"model": ErrorOut}
        for code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    },
)

LogDate = Annotated[
    date | None,
    Query(ge=date(2000, 1, 1), le=date(2999, 12, 31), description="依系統時區，包含當天"),
]


@router.get("", summary="操作紀錄")
def list_audit_logs(
    login: AdminLogin,
    db: DbSession,
    search: Annotated[SearchText, Query(description="操作人、內容或 IP 位址的一部分")] = "",
    entity_type: AuditedEntity | None = None,
    date_from: LogDate = None,
    date_to: LogDate = None,
    page: PageNumber = 1,
    page_size: PageSize = 50,
) -> AuditLogListOut:
    """由新到舊排列。紀錄只能查詢，不能修改或刪除。"""
    rows, total = audit_logs.list_audit_logs(
        db,
        AuditLogFilters(search.strip(), entity_type, date_from, date_to),
        page=page,
        page_size=page_size,
    )
    return AuditLogListOut(
        items=[
            AuditLogOut(
                id=log.id,
                created_at=log.created_at,
                username=user.username if user else None,
                display_name=user.display_name if user else None,
                session_id=log.session_id,
                device_label=log.device_label,
                ip_address=log.ip_address,
                entity_type=AuditedEntity(log.entity_type),
                message=log.message,
                changes=log.changes or {},
            )
            for log, user in rows
        ],
        total=total,
    )
