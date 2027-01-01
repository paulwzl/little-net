from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import User, UserSession
from app.services.admin_changes import begin_admin_change
from app.services.audit_logs import AuditedEntity, add_audit_log
from app.services.auth import (
    CurrentLogin,
    active_session_conditions,
    revoke_sessions,
)
from app.services.errors import ConflictError, NotFoundError


def list_active_sessions(
    db: Session, *, page: int, page_size: int
) -> tuple[Sequence[tuple[UserSession, User]], int]:
    active_sessions = (
        select(UserSession, User)
        .join(User, User.id == UserSession.user_id)
        .where(*active_session_conditions(db, datetime.now(UTC)))
    )
    total = db.scalar(select(func.count()).select_from(active_sessions.subquery())) or 0
    rows = db.execute(
        active_sessions.order_by(UserSession.last_seen_at.desc(), UserSession.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(session, user) for session, user in rows], total


def end_session(db: Session, login: CurrentLogin, session_id: int) -> None:
    actor = begin_admin_change(db, login)
    if session_id == login.session.id:
        raise ConflictError("current_session", "要登出目前的裝置，請使用「登出」")
    device_owner = (
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(UserSession.id == session_id)
    )
    # 修改密碼時先鎖定使用者，再登出裝置；這裡順序不同的話，兩邊會互相等待
    db.execute(device_owner.with_for_update(key_share=True, of=User))
    user = db.scalar(device_owner.where(*active_session_conditions(db, datetime.now(UTC))))
    if user is None:
        raise NotFoundError("session_not_found", "這個裝置已經登出")
    revoke_sessions(db, user, UserSession.id == session_id)
    add_audit_log(
        db,
        actor,
        AuditedEntity.USER_SESSIONS,
        session_id,
        f"強制登出使用者 {user.username} 的裝置（登入編號 {session_id}）",
    )
    db.commit()
