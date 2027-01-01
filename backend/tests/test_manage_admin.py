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
CHOSEN = "出貨主機-first-phrase"
REPLACEMENT = "出貨主機-second-phrase"


@pytest.fixture(autouse=True)
def command_uses_test_transaction(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.manage_admin.get_engine", db.connection)


@pytest.fixture
def browser(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def typed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """使用者依序輸入的內容；用完後重複輸入同一個密碼。"""
    entries: list[str] = []
    monkeypatch.setattr(
        "app.manage_admin.getpass", lambda prompt: entries.pop(0) if entries else CHOSEN
    )
    return entries


def failure_message(capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
    assert main(arguments) == 1
    output = capsys.readouterr()
    assert output.out == ""
    return output.err.strip()


def log_in(browser: TestClient, password: str = CHOSEN, username: str = "admin") -> int:
    return browser.post(LOGIN, json={"username": username, "password": password}).status_code


def add_warehouse_user(db: Session, username: str) -> None:
    role = db.scalars(select(Role).where(Role.code == "warehouse")).one()
    db.add(
        User(
            username=username, display_name="倉管", password_hash=PLACEHOLDER_HASH, role_id=role.id
        )
    )
    db.commit()


def test_created_admin_can_log_in(browser: TestClient) -> None:
    assert main(["create"]) == 0

    assert log_in(browser) == 200
    current_user = browser.get(ME).json()
    assert current_user["role_code"] == "admin"
    assert current_user["must_change_password"] is False


def test_admin_name_can_be_chosen(browser: TestClient) -> None:
    assert main(["create", "--username", " Chief "]) == 0

    assert log_in(browser, username="chief") == 200


def test_different_entries_are_rejected(
    db: Session, capsys: pytest.CaptureFixture[str], typed: list[str]
) -> None:
    typed += [CHOSEN, REPLACEMENT]

    assert failure_message(capsys, "create") == "兩次輸入的密碼不同，請重新執行"
    assert db.scalars(select(User)).all() == []


@pytest.mark.parametrize(
    ("password", "message"),
    [
        ("出貨主機-short", "密碼長度須為 15 到 128 個字"),
        ("qwertyuiopasdfg", "這個密碼太容易被猜到，請改用其他密碼"),
        ("Admin-first-phrase", "密碼不可包含帳號"),
    ],
)
def test_unsuitable_password_is_rejected(
    browser: TestClient,
    capsys: pytest.CaptureFixture[str],
    typed: list[str],
    password: str,
    message: str,
) -> None:
    typed += [password, password]
    assert failure_message(capsys, "create") == message

    assert main(["create"]) == 0
    capsys.readouterr()
    typed += [password, password]
    assert failure_message(capsys, "reset") == message
    assert log_in(browser) == 200


def test_second_admin_is_not_created(capsys: pytest.CaptureFixture[str]) -> None:
    main(["create"])
    capsys.readouterr()

    message = failure_message(capsys, "create", "--username", "another")

    assert message == "已有系統管理員 admin，忘記密碼時請改用 reset"


def test_admin_can_be_created_when_others_are_disabled(db: Session, browser: TestClient) -> None:
    main(["create"])
    db.scalars(select(User)).one().is_active = False
    db.commit()

    assert main(["create", "--username", "successor"]) == 0

    assert log_in(browser, username="successor") == 200


def test_name_of_another_user_is_rejected(db: Session, capsys: pytest.CaptureFixture[str]) -> None:
    add_warehouse_user(db, "Admin")

    assert failure_message(capsys, "create") == "帳號 admin 已被使用，請改用其他名稱"


@pytest.mark.parametrize("username", [" ", "a" * 101])
def test_invalid_name_is_rejected(capsys: pytest.CaptureFixture[str], username: str) -> None:
    message = failure_message(capsys, "create", "--username", username)

    assert message == "帳號長度須為 1 到 100 個字"


def test_reset_replaces_password_unlocks_and_logs_out(
    db: Session, browser: TestClient, typed: list[str]
) -> None:
    main(["create"])
    log_in(browser)
    user = db.scalars(select(User)).one()
    user.must_change_password = True
    user.temporary_password_expires_at = datetime.now(UTC)
    user.failed_login_count = MAX_FAILED_LOGINS
    user.locked_until = datetime.now(UTC) + timedelta(minutes=15)
    db.commit()

    typed += [REPLACEMENT, REPLACEMENT]
    assert main(["reset", "--username", "ADMIN"]) == 0
    db.expire_all()

    assert browser.get(ME).status_code == 401
    assert log_in(browser, CHOSEN) == 401
    assert log_in(browser, REPLACEMENT) == 200
    assert browser.get(ME).json()["must_change_password"] is False
    assert user.temporary_password_expires_at is None


def test_reset_only_applies_to_active_admins(
    db: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    add_warehouse_user(db, "keeper")
    main(["create"])
    capsys.readouterr()
    db.scalars(select(User).where(User.username == "admin")).one().is_active = False
    db.commit()

    for username in ("keeper", "admin", "nobody"):
        message = failure_message(capsys, "reset", "--username", username)
        assert message == f"找不到啟用中的系統管理員 {username}"


def test_commands_are_audited_and_never_show_password(
    db: Session, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    main(["create"])
    main(["reset"])

    messages = db.scalars(select(AuditLog.message).order_by(AuditLog.id)).all()
    assert messages == [
        "以主機指令建立系統管理員 admin",
        "以主機指令重設使用者 admin 的密碼，並登出所有裝置",
    ]
    output = capsys.readouterr()
    for text in (output.out, output.err, caplog.text, db.scalars(select(User.password_hash)).one()):
        assert CHOSEN not in text
