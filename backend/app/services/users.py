from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Role, User
from app.services.admin_changes import begin_admin_change
from app.services.audit_logs import AuditActor, AuditedEntity, add_audit_log
from app.services.auth import (
    ADMIN_ROLE_CODE,
    CurrentLogin,
    revoke_sessions,
    temporary_password_expired,
)
from app.services.errors import ConflictError, NotFoundError
from app.services.passwords import generate_temporary_password, hash_password

TEMPORARY_PASSWORD_LIFETIME = timedelta(days=7)


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"
    LOCKED = "locked"
    PASSWORD_CHANGE_REQUIRED = "password_change_required"  # noqa: S105  狀態名稱，不是密碼
    TEMPORARY_PASSWORD_EXPIRED = "temporary_password_expired"  # noqa: S105  狀態名稱，不是密碼


@dataclass(frozen=True)
class UserDetail:
    user: User
    role_name: str
    status: UserStatus


@dataclass(frozen=True)
class NewTemporaryPassword:
    detail: UserDetail
    password: str


def list_users(
    db: Session, *, search: str, is_active: bool | None, page: int, page_size: int
) -> tuple[Sequence[UserDetail], int]:
    conditions = []
    if search:
        conditions.append(
            or_(
                User.username.icontains(search, autoescape=True),
                User.display_name.icontains(search, autoescape=True),
            )
        )
    if is_active is not None:
        conditions.append(User.is_active.is_(is_active))

    total = db.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
    users = db.scalars(
        select(User)
        .where(*conditions)
        .order_by(User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [_detail(db, user) for user in users], total


def create_user(
    db: Session, login: CurrentLogin, username: str, display_name: str
) -> NewTemporaryPassword:
    # 其他角色的權限尚未設定，目前只能新增系統管理員
    role = db.scalars(select(Role).where(Role.code == ADMIN_ROLE_CODE)).one()
    actor = begin_admin_change(db, login)
    password = generate_temporary_password()
    user = User(username=username, display_name=display_name, role_id=role.id)
    _set_temporary_password(user, password)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(
            "username_duplicated", f"帳號 {username} 已經有人使用", "username"
        ) from error
    _add_log(db, actor, user, f"新增使用者 {username}")
    db.commit()
    return NewTemporaryPassword(_detail(db, user), password)


def update_user(
    db: Session,
    login: CurrentLogin,
    user_id: int,
    *,
    display_name: str | None,
    is_active: bool | None,
) -> UserDetail:
    actor = begin_admin_change(db, login)
    user = _get_user_for_update(db, user_id)

    if display_name is not None and display_name != user.display_name:
        changes: dict[str, object] = {
            "display_name": {"old": user.display_name, "new": display_name}
        }
        user.display_name = display_name
        _add_log(db, actor, user, f"修改使用者 {user.username} 的姓名", changes)

    if is_active is False and user.is_active:
        if user.id == actor.user_id:
            raise ConflictError("own_account_disable", "不能停用自己的帳號")
        user.is_active = False
        revoke_sessions(db, user)
        _add_log(db, actor, user, f"停用使用者 {user.username}，並登出所有裝置")
    elif is_active and not user.is_active:
        user.is_active = True
        _add_log(db, actor, user, f"重新啟用使用者 {user.username}")

    db.commit()
    return _detail(db, user)


def reset_password(db: Session, login: CurrentLogin, user_id: int) -> NewTemporaryPassword:
    actor = begin_admin_change(db, login)
    if user_id == actor.user_id:
        raise ConflictError("own_password_reset", "請到「設定」修改自己的密碼")
    user = _get_user_for_update(db, user_id)

    password = generate_temporary_password()
    _set_temporary_password(user, password)
    user.failed_login_count = 0
    user.locked_until = None
    revoke_sessions(db, user)
    _add_log(db, actor, user, f"重設使用者 {user.username} 的密碼，並登出所有裝置")
    db.commit()
    return NewTemporaryPassword(_detail(db, user), password)


def unlock_user(db: Session, login: CurrentLogin, user_id: int) -> None:
    actor = begin_admin_change(db, login)
    user = _get_user_for_update(db, user_id)
    if not _is_locked(user, datetime.now(UTC)):
        return
    user.failed_login_count = 0
    user.locked_until = None
    _add_log(db, actor, user, f"解除使用者 {user.username} 的登入鎖定")
    db.commit()


def _add_log(
    db: Session,
    actor: AuditActor,
    user: User,
    message: str,
    changes: dict[str, object] | None = None,
) -> None:
    add_audit_log(db, actor, AuditedEntity.USERS, user.id, message, changes)


def _set_temporary_password(user: User, password: str) -> None:
    user.password_hash = hash_password(password)
    user.must_change_password = True
    user.temporary_password_expires_at = datetime.now(UTC) + TEMPORARY_PASSWORD_LIFETIME


def _get_user_for_update(db: Session, user_id: int) -> User:
    user = db.get(User, user_id, with_for_update={"key_share": True})
    if user is None:
        raise NotFoundError("user_not_found", "找不到這位使用者")
    return user


def _detail(db: Session, user: User) -> UserDetail:
    return UserDetail(
        user=user,
        role_name=db.get_one(Role, user.role_id).name,
        status=_status(user, datetime.now(UTC)),
    )


def _status(user: User, now: datetime) -> UserStatus:
    if not user.is_active:
        return UserStatus.DISABLED
    if _is_locked(user, now):
        return UserStatus.LOCKED
    if temporary_password_expired(user, now):
        return UserStatus.TEMPORARY_PASSWORD_EXPIRED
    if user.must_change_password:
        return UserStatus.PASSWORD_CHANGE_REQUIRED
    return UserStatus.ACTIVE


def _is_locked(user: User, now: datetime) -> bool:
    return user.locked_until is not None and user.locked_until > now
