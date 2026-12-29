import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.main import app
from app.manage_admin import main
from app.models import AuditLog, Role, User
from app.services.auth import MAX_FAILED_LOGINS

LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
PLACEHOLDER_HASH = "placeholder"


@pytest.fixture(autouse=True)
def command_uses_test_transaction(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.manage_admin.get_engine", db.connection)


@pytest.fixture
def browser(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()


def run(capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
    assert main(arguments) == 0
    return capsys.readouterr().out.split("一次性密碼：")[1].splitlines()[0]


def failure_message(capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
    assert main(arguments) == 1
    output = capsys.readouterr()
    assert output.out == ""
    return output.err.strip()


def log_in(browser: TestClient, password: str, username: str = "admin") -> int:
    return browser.post(LOGIN, json={"username": username, "password": password}).status_code


def add_warehouse_user(db: Session, username: str) -> None:
    role = db.scalars(select(Role).where(Role.code == "warehouse")).one()
    db.add(
        User(
            username=username, display_name="倉管", password_hash=PLACEHOLDER_HASH, role_id=role.id
        )
    )
    db.commit()


def test_created_admin_can_log_in_and_must_change_password(
    browser: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    one_time_password = run(capsys, "create")

    assert log_in(browser, one_time_password) == 200
    current_user = browser.get(ME).json()
    assert current_user["role_code"] == "admin"
    assert current_user["must_change_password"] is True


def test_admin_name_can_be_chosen(browser: TestClient, capsys: pytest.CaptureFixture[str]) -> None:
    one_time_password = run(capsys, "create", "--username", " Chief ")

    assert log_in(browser, one_time_password, "chief") == 200


def test_second_admin_is_not_created(capsys: pytest.CaptureFixture[str]) -> None:
    run(capsys, "create")

    message = failure_message(capsys, "create", "--username", "another")

    assert message == "已有系統管理員 admin，忘記密碼時請改用 reset"


def test_admin_can_be_created_when_others_are_disabled(
    db: Session, browser: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    run(capsys, "create")
    db.scalars(select(User)).one().is_active = False
    db.commit()

    one_time_password = run(capsys, "create", "--username", "successor")

    assert log_in(browser, one_time_password, "successor") == 200


def test_name_of_another_user_is_rejected(db: Session, capsys: pytest.CaptureFixture[str]) -> None:
    add_warehouse_user(db, "Admin")

    assert failure_message(capsys, "create") == "帳號 admin 已被使用，請改用其他名稱"


@pytest.mark.parametrize("username", [" ", "a" * 101])
def test_invalid_name_is_rejected(capsys: pytest.CaptureFixture[str], username: str) -> None:
    message = failure_message(capsys, "create", "--username", username)

    assert message == "帳號長度須為 1 到 100 個字"


def test_reset_replaces_password_unlocks_and_logs_out(
    db: Session, browser: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    old_password = run(capsys, "create")
    log_in(browser, old_password)
    user = db.scalars(select(User)).one()
    user.must_change_password = False
    user.failed_login_count = MAX_FAILED_LOGINS
    user.locked_until = datetime.now(UTC) + timedelta(minutes=15)
    db.commit()

    new_password = run(capsys, "reset", "--username", "ADMIN")
    db.expire_all()

    assert browser.get(ME).status_code == 401
    assert log_in(browser, old_password) == 401
    assert log_in(browser, new_password) == 200
    assert browser.get(ME).json()["must_change_password"] is True


def test_reset_only_applies_to_active_admins(
    db: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    add_warehouse_user(db, "keeper")
    run(capsys, "create")
    db.scalars(select(User).where(User.username == "admin")).one().is_active = False
    db.commit()

    for username in ("keeper", "admin", "nobody"):
        message = failure_message(capsys, "reset", "--username", username)
        assert message == f"找不到啟用中的系統管理員 {username}"


def test_commands_are_audited_without_password(
    db: Session, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    passwords = [run(capsys, "create"), run(capsys, "reset")]
    db.expire_all()

    messages = db.scalars(select(AuditLog.message).order_by(AuditLog.id)).all()
    assert messages == ["以主機指令建立系統管理員", "以主機指令重設密碼，並登出所有裝置"]
    assert passwords[0] != passwords[1]
    for password in passwords:
        assert password not in caplog.text
        assert password not in db.scalars(select(User.password_hash)).one()
