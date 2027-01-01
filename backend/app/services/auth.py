import hashlib
import hmac
import math
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, func, or_, select, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AuditLog, Role, RolePermission, User, UserSession
from app.services.errors import (
    InvalidInputError,
    NotAuthenticatedError,
    PermissionDeniedError,
    TooManyAttemptsError,
)
from app.services.login_limits import get_login_limits
from app.services.passwords import (
    ensure_acceptable_password,
    hash_password,
    password_matches,
    unknown_user_hash,
)

ADMIN_ROLE_CODE = "admin"
MAX_FAILED_LOGINS = 5
LOCK_TIME = timedelta(minutes=15)
LAST_SEEN_UPDATE_INTERVAL = timedelta(minutes=1)
DEVICE_LABEL_MAX_LENGTH = 300


@dataclass(frozen=True)
class CurrentLogin:
    user: User
    role: Role
    session: UserSession
    permissions: frozenset[str]
    csrf_token: str


@dataclass(frozen=True)
class NewLogin:
    current: CurrentLogin
    token: str
    max_time: timedelta


def log_in(
    db: Session, username: str, password: str, device_label: str | None, ip_address: str | None
) -> NewLogin:
    user = db.scalar(select(User).where(func.lower(User.username) == func.lower(username)))
    if user is None:
        # 帳號不存在時也計算一次，避免從回應時間猜出有哪些帳號
        password_matches(unknown_user_hash(), password)
        raise _login_failed()
    if not _verify_password(db, user, password) or not user.is_active:
        raise _login_failed()

    now = datetime.now(UTC)
    if temporary_password_expired(user, now):
        raise NotAuthenticatedError(
            "temporary_password_expired", "臨時密碼已過期，請聯絡系統管理員重設"
        )
    max_time = get_login_limits(db).max_time
    token = secrets.token_urlsafe(32)
    session = UserSession(
        user_id=user.id,
        token_hash=_hash_token(token),
        device_label=device_label[:DEVICE_LABEL_MAX_LENGTH] if device_label else None,
        ip_address=ip_address,
        last_seen_at=now,
        expires_at=now + max_time,
    )
    db.add(session)
    user.last_login_at = now
    db.commit()
    return NewLogin(_current_login(db, user, session, token), token, max_time)


def find_login(db: Session, token: str | None) -> CurrentLogin:
    if token is None:
        raise not_logged_in()
    now = datetime.now(UTC)
    row = db.execute(
        select(UserSession, User)
        .join(User, User.id == UserSession.user_id)
        .where(UserSession.token_hash == _hash_token(token), *active_session_conditions(db, now))
    ).one_or_none()
    if row is None:
        raise not_logged_in()
    session, user = row
    if now - session.last_seen_at >= LAST_SEEN_UPDATE_INTERVAL:
        session.last_seen_at = now
        db.commit()
    return _current_login(db, user, session, token)


def log_out(db: Session, login: CurrentLogin) -> None:
    login.session.revoked_at = datetime.now(UTC)
    db.commit()


def change_password(
    db: Session, login: CurrentLogin, current_password: str, new_password: str
) -> None:
    user = login.user
    if not _verify_password(db, user, current_password):
        raise InvalidInputError(
            "current_password_incorrect", "目前的密碼不正確", "current_password"
        )
    ensure_acceptable_password(new_password, user.username, "new_password")
    if new_password == current_password:
        raise InvalidInputError("password_unchanged", "新密碼不可與目前的密碼相同", "new_password")

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    user.temporary_password_expires_at = None
    revoke_sessions(db, user, UserSession.id != login.session.id)
    add_user_audit_log(db, user, user.id, "修改自己的密碼，並登出其他裝置")
    db.commit()


def ensure_csrf_token(login: CurrentLogin, csrf_token: str | None) -> None:
    if csrf_token is None or not hmac.compare_digest(
        csrf_token.encode(), login.csrf_token.encode()
    ):
        raise PermissionDeniedError("csrf_token_invalid", "頁面已過期，請重新整理後再試")


def ensure_password_changed(login: CurrentLogin) -> None:
    if login.user.must_change_password:
        raise PermissionDeniedError("password_change_required", "請先修改密碼，再使用其他功能")


def ensure_admin(login: CurrentLogin) -> None:
    if login.role.code != ADMIN_ROLE_CODE:
        raise _permission_denied()


def ensure_permission(login: CurrentLogin, permission: str) -> None:
    if login.role.code != ADMIN_ROLE_CODE and permission not in login.permissions:
        raise _permission_denied()


def temporary_password_expired(user: User, now: datetime) -> bool:
    expires_at = user.temporary_password_expires_at
    return user.must_change_password and expires_at is not None and expires_at <= now


def active_session_conditions(db: Session, now: datetime) -> tuple[ColumnElement[bool], ...]:
    return (
        UserSession.revoked_at.is_(None),
        UserSession.expires_at > now,
        UserSession.last_seen_at > now - get_login_limits(db).idle_time,
        User.is_active.is_(True),
        or_(
            User.must_change_password.is_(False),
            User.temporary_password_expires_at.is_(None),
            User.temporary_password_expires_at > now,
        ),
    )


def add_user_audit_log(
    db: Session,
    user: User,
    actor_id: int | None,
    message: str,
    changes: dict[str, object] | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=actor_id,
            entity_type="users",
            entity_id=user.id,
            message=message,
            changes=changes,
        )
    )


def revoke_sessions(db: Session, user: User, *conditions: ColumnElement[bool]) -> None:
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None), *conditions)
        .values(revoked_at=datetime.now(UTC))
    )


def _verify_password(db: Session, user: User, password: str) -> bool:
    # 鎖住該筆帳號，避免同時送出大量請求來規避失敗次數限制
    db.refresh(user, with_for_update=True)
    now = datetime.now(UTC)
    if user.locked_until is not None:
        if user.locked_until > now:
            raise _locked(user.locked_until - now)
        user.locked_until = None
        user.failed_login_count = 0

    if password_matches(user.password_hash, password):
        user.failed_login_count = 0
        return True

    user.failed_login_count += 1
    if user.failed_login_count >= MAX_FAILED_LOGINS:
        user.locked_until = now + LOCK_TIME
        add_user_audit_log(db, user, None, f"密碼連續錯誤 {MAX_FAILED_LOGINS} 次，暫時鎖定帳號")
        db.commit()
        raise _locked(LOCK_TIME)
    db.commit()
    return False


def _current_login(db: Session, user: User, session: UserSession, token: str) -> CurrentLogin:
    return CurrentLogin(
        user=user,
        role=db.get_one(Role, user.role_id),
        session=session,
        permissions=frozenset(
            db.scalars(
                select(RolePermission.permission).where(RolePermission.role_id == user.role_id)
            )
        ),
        csrf_token=_csrf_token(token),
    )


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _csrf_token(token: str) -> str:
    key = get_settings().secret_key.get_secret_value().encode()
    return hmac.new(key, f"csrf:{token}".encode(), hashlib.sha256).hexdigest()


def _login_failed() -> NotAuthenticatedError:
    return NotAuthenticatedError("login_failed", "帳號或密碼錯誤")


def _permission_denied() -> PermissionDeniedError:
    return PermissionDeniedError("permission_denied", "您沒有使用這項功能的權限")


def not_logged_in() -> NotAuthenticatedError:
    return NotAuthenticatedError("not_logged_in", "尚未登入或登入已逾時，請重新登入")


def _locked(remaining: timedelta) -> TooManyAttemptsError:
    minutes = math.ceil(remaining / timedelta(minutes=1))
    return TooManyAttemptsError(
        "account_locked", f"密碼連續錯誤次數過多，請於 {minutes} 分鐘後再試"
    )
