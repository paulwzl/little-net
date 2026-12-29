import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Role, User
from app.services.auth import ADMIN_ROLE_CODE, add_user_audit_log, revoke_sessions
from app.services.errors import InvalidInputError
from app.services.passwords import hash_password

USERNAME_MAX_LENGTH = 100
# 不含容易看錯的 0、o、1、l、i
EASY_TO_READ_CHARACTERS = "abcdefghjkmnpqrstuvwxyz23456789"


def create_first_admin(db: Session, username: str) -> str:
    username = username.strip()
    if not 1 <= len(username) <= USERNAME_MAX_LENGTH:
        raise InvalidInputError(
            "username_length_invalid", f"帳號長度須為 1 到 {USERNAME_MAX_LENGTH} 個字", "username"
        )
    role = db.scalars(select(Role).where(Role.code == ADMIN_ROLE_CODE)).one()
    existing_admin = db.scalar(
        select(User.username).where(User.role_id == role.id, User.is_active).limit(1)
    )
    if existing_admin is not None:
        raise InvalidInputError(
            "admin_exists", f"已有系統管理員 {existing_admin}，忘記密碼時請改用 reset"
        )
    if _find_user(db, username) is not None:
        raise InvalidInputError(
            "username_duplicated", f"帳號 {username} 已被使用，請改用其他名稱", "username"
        )

    one_time_password = _new_one_time_password()
    user = User(
        username=username,
        display_name=role.name,
        password_hash=hash_password(one_time_password),
        role_id=role.id,
        must_change_password=True,
    )
    db.add(user)
    db.flush()
    add_user_audit_log(db, user, None, "以主機指令建立系統管理員")
    db.commit()
    return one_time_password


def reset_admin_password(db: Session, username: str) -> str:
    user = _find_user(db, username.strip())
    if user is None or not user.is_active or db.get_one(Role, user.role_id).code != ADMIN_ROLE_CODE:
        raise InvalidInputError(
            "admin_not_found", f"找不到啟用中的系統管理員 {username}", "username"
        )

    one_time_password = _new_one_time_password()
    user.password_hash = hash_password(one_time_password)
    user.must_change_password = True
    user.failed_login_count = 0
    user.locked_until = None
    revoke_sessions(db, user)
    add_user_audit_log(db, user, None, "以主機指令重設密碼，並登出所有裝置")
    db.commit()
    return one_time_password


def _find_user(db: Session, username: str) -> User | None:
    return db.scalar(
        select(User).where(func.lower(User.username) == func.lower(username)).with_for_update()
    )


def _new_one_time_password() -> str:
    return "-".join(
        "".join(secrets.choice(EASY_TO_READ_CHARACTERS) for _ in range(5)) for _ in range(4)
    )
