from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Role, User, UserSession
from app.services.audit_logs import AuditActor
from app.services.auth import (
    ADMIN_ROLE_CODE,
    CurrentLogin,
    active_session_conditions,
    not_logged_in,
)


def begin_admin_change(db: Session, login: CurrentLogin) -> AuditActor:
    """後台的修改逐一進行，並回傳操作人。"""
    db.execute(select(Role.id).where(Role.code == ADMIN_ROLE_CODE).with_for_update(key_share=True))
    # 等待期間，操作人可能已被另一位系統管理員停用或登出
    session_id = db.scalar(
        select(UserSession.id)
        .join(User, User.id == UserSession.user_id)
        .where(
            UserSession.id == login.session.id, *active_session_conditions(db, datetime.now(UTC))
        )
    )
    if session_id is None:
        raise not_logged_in()
    return login.actor
