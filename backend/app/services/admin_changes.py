from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Role, User, UserSession
from app.services.auth import (
    ADMIN_ROLE_CODE,
    CurrentLogin,
    active_session_conditions,
    not_logged_in,
)


def begin_admin_change(db: Session, login: CurrentLogin) -> int:
    """後台的修改逐一進行，並回傳操作人的編號。"""
    db.execute(select(Role.id).where(Role.code == ADMIN_ROLE_CODE).with_for_update(key_share=True))
    # 等待期間，操作人可能已被另一位系統管理員停用或登出
    actor_id = db.scalar(
        select(User.id)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.id == login.session.id, *active_session_conditions(db, datetime.now(UTC))
        )
    )
    if actor_id is None:
        raise not_logged_in()
    return actor_id
