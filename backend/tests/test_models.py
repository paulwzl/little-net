from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.models import AuditLog, Role, RolePermission, SystemSetting, User, UserSession

PLACEHOLDER_HASH = "placeholder"


def add_user(db: Session, username: str = "tester") -> User:
    role = db.scalars(select(Role).where(Role.code == "warehouse")).one()
    user = User(
        username=username, display_name="測試人員", password_hash=PLACEHOLDER_HASH, role_id=role.id
    )
    db.add(user)
    db.flush()
    return user


def test_default_roles_exist(db: Session) -> None:
    roles = {role.code: role.name for role in db.scalars(select(Role))}

    assert roles == {
        "admin": "系統管理員",
        "warehouse": "倉管",
        "customs": "關務",
        "manager": "主管",
    }


def test_new_user_is_active_and_not_locked(db: Session) -> None:
    user = add_user(db)

    assert user.is_active is True
    assert user.must_change_password is False
    assert user.failed_login_count == 0
    assert user.locked_until is None
    assert user.created_at.tzinfo is not None


def test_username_cannot_be_duplicated(db: Session) -> None:
    add_user(db, "same-name")

    with pytest.raises(IntegrityError, match="uq_users_username"):
        add_user(db, "same-name")


def test_username_ignores_letter_case(db: Session) -> None:
    add_user(db, "Same-Name")

    with pytest.raises(IntegrityError, match="uq_users_username_lower"):
        add_user(db, "same-name")


def test_role_in_use_cannot_be_deleted(db: Session) -> None:
    user = add_user(db)

    with pytest.raises(IntegrityError, match="fk_users_role_id_roles"):
        db.execute(text("DELETE FROM roles WHERE id = :id"), {"id": user.role_id})


def test_role_permission_cannot_be_duplicated(db: Session) -> None:
    role = db.scalars(select(Role).where(Role.code == "customs")).one()
    db.add_all(RolePermission(role_id=role.id, permission="parts.view") for _ in range(2))

    with pytest.raises(IntegrityError, match="uq_role_permissions_role_id_permission"):
        db.flush()


def test_session_token_cannot_be_duplicated(db: Session) -> None:
    user = add_user(db)
    now = datetime.now(UTC)
    db.add_all(
        UserSession(
            user_id=user.id,
            token_hash=PLACEHOLDER_HASH,
            last_seen_at=now,
            expires_at=now + timedelta(days=7),
        )
        for _ in range(2)
    )

    with pytest.raises(IntegrityError, match="uq_user_sessions_token_hash"):
        db.flush()


def test_audit_log_can_be_written_by_system(db: Session) -> None:
    log = AuditLog(entity_type="parts", message="修改品名", changes={"name": ["甲", "乙"]})
    db.add(log)
    db.flush()
    db.expire(log)

    assert log.user_id is None
    assert log.changes == {"name": ["甲", "乙"]}


@pytest.mark.parametrize("value", [False, 2, "Asia/Taipei", {"idle_hours": 8}])
def test_setting_keeps_value_type(db: Session, value: object) -> None:
    setting = SystemSetting(key="sample", value=value)
    db.add(setting)
    db.flush()
    db.expire(setting)

    assert setting.value == value
    assert type(setting.value) is type(value)


def test_setting_rejects_outdated_edit(db: Session) -> None:
    setting = SystemSetting(key="sample", value=1)
    db.add(setting)
    db.flush()
    assert setting.version == 1

    db.execute(text("UPDATE system_settings SET version = 2 WHERE key = 'sample'"))
    setting.value = 3

    with pytest.raises(StaleDataError):
        db.flush()
