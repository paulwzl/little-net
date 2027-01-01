import json
import logging
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import SESSION_COOKIE, require_permission
from app.api.errors import register_error_handlers
from app.db import get_db, get_engine
from app.main import app
from app.models import AuditLog, Role, RolePermission, SystemSetting, User, UserSession
from app.services import auth
from app.services.audit_logs import RequestSource
from app.services.auth import CurrentLogin
from app.services.errors import NotAuthenticatedError, ServiceError
from app.services.passwords import hash_password

LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/auth/me"
CHANGE = "/api/v1/auth/change-password"

CURRENT = "春天出貨順利-original-phrase"
REPLACEMENT = "秋天出貨順利-another-phrase"
WRONG = "not-the-right-phrase"
SOURCE = RequestSource("Test Browser", "192.0.2.1")

PUBLIC_APIS = {("POST", LOGIN), ("GET", "/api/v1/health")}


@pytest.fixture
def user(db: Session) -> User:
    role = db.scalars(select(Role).where(Role.code == "warehouse")).one()
    new_user = User(
        username="Tester",
        display_name="測試人員",
        password_hash=hash_password(CURRENT),
        role_id=role.id,
    )
    db.add(new_user)
    db.commit()
    return new_user


def client_for(application: FastAPI, db: Session) -> TestClient:
    application.dependency_overrides[get_db] = lambda: db
    return TestClient(application, base_url="https://testserver")


@pytest.fixture
def browser(db: Session) -> Iterator[TestClient]:
    with client_for(app, db) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def other_browser(browser: TestClient) -> TestClient:
    return TestClient(app, base_url="https://testserver")


def log_in(browser: TestClient, password: str = CURRENT, username: str = "Tester") -> Response:
    return browser.post(LOGIN, json={"username": username, "password": password})


def csrf_headers(login_response: Response) -> dict[str, str]:
    return {"X-CSRF-Token": login_response.json()["csrf_token"]}


def change_password(
    browser: TestClient, headers: dict[str, str], current: str = CURRENT, new: str = REPLACEMENT
) -> Response:
    return browser.post(
        CHANGE, headers=headers, json={"current_password": current, "new_password": new}
    )


def test_login_returns_user_without_sensitive_fields(browser: TestClient, user: User) -> None:
    response = log_in(browser)

    assert response.status_code == 200
    body = response.json()
    assert body.pop("csrf_token")
    assert body == {
        "id": user.id,
        "username": "Tester",
        "display_name": "測試人員",
        "role_code": "warehouse",
        "role_name": "倉管",
        "permissions": [],
        "must_change_password": False,
    }
    assert browser.get(ME).json() == response.json()


def test_login_cookie_is_protected(browser: TestClient, user: User) -> None:
    cookie = log_in(browser).headers["set-cookie"]

    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=lax" in cookie


@pytest.mark.parametrize("username", ["tester", "TESTER", " Tester "])
def test_username_ignores_case_and_outer_spaces(
    browser: TestClient, user: User, username: str
) -> None:
    assert log_in(browser, username=username).status_code == 200


def test_unknown_user_and_wrong_password_look_the_same(browser: TestClient, user: User) -> None:
    unknown = log_in(browser, username="nobody")
    wrong = log_in(browser, WRONG)

    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_disabled_user_cannot_log_in(browser: TestClient, db: Session, user: User) -> None:
    user.is_active = False
    db.commit()

    assert log_in(browser).json()["code"] == "login_failed"


def test_disabling_user_ends_existing_login(browser: TestClient, db: Session, user: User) -> None:
    log_in(browser)
    user.is_active = False
    db.commit()

    assert browser.get(ME).status_code == 401


def test_account_is_locked_on_fifth_failure(browser: TestClient, db: Session, user: User) -> None:
    responses = [log_in(browser, WRONG) for _ in range(5)]

    assert [response.status_code for response in responses] == [401, 401, 401, 401, 429]
    locked = log_in(browser)
    assert locked.status_code == 429
    assert locked.json()["message"] == "密碼連續錯誤次數過多，請於 15 分鐘後再試"
    assert db.scalars(select(AuditLog.message)).all() == [
        *["帳號 Tester 登入失敗：密碼錯誤"] * 5,
        "帳號 Tester 密碼連續錯誤 5 次，暫時鎖定",
    ]


@pytest.fixture
def committed_user(
    delete_committed_users: Callable[[list[int]], None],
) -> Iterator[User]:
    """同時操作須使用多個資料庫連線，資料要真的寫入，結束後刪除。"""
    with Session(get_engine(), expire_on_commit=False) as session:
        role = session.scalars(select(Role).where(Role.code == "warehouse")).one()
        new_user = User(
            username="concurrent-tester",
            display_name="測試人員",
            password_hash=hash_password(CURRENT),
            role_id=role.id,
        )
        session.add(new_user)
        session.commit()
        yield new_user
    delete_committed_users([new_user.id])


def test_simultaneous_wrong_passwords_cannot_bypass_lock(committed_user: User) -> None:
    def failure_code(attempt: int) -> str:
        with Session(get_engine()) as session, pytest.raises(ServiceError) as error:
            auth.log_in(session, committed_user.username, f"{WRONG}-{attempt}", SOURCE)
        return error.value.code

    with ThreadPoolExecutor(max_workers=10) as executor:
        codes = Counter(executor.map(failure_code, range(10)))

    assert codes == {"login_failed": 4, "account_locked": 6}


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"is_active": False}, "帳號已停用"),
        (
            {
                "must_change_password": True,
                "temporary_password_expires_at": datetime(2026, 1, 1, tzinfo=UTC),
            },
            "臨時密碼已過期",
        ),
    ],
    ids=["disabled", "expired"],
)
def test_rejected_login_with_correct_password_is_saved(
    committed_user: User, values: dict[str, object], message: str
) -> None:
    with Session(get_engine()) as session:
        session.execute(update(User).where(User.id == committed_user.id).values(values))
        session.commit()

    with Session(get_engine()) as session, pytest.raises(NotAuthenticatedError):
        auth.log_in(session, committed_user.username, CURRENT, SOURCE)

    with Session(get_engine()) as session:
        saved = session.scalars(select(AuditLog.message)).all()
    assert saved == [f"帳號 concurrent-tester 登入失敗：{message}"]


def test_success_resets_failure_count(browser: TestClient, user: User) -> None:
    for _ in range(2):
        for _ in range(4):
            log_in(browser, WRONG)
        assert log_in(browser).status_code == 200


def test_lock_expires_and_allows_five_more_attempts(
    browser: TestClient, db: Session, user: User
) -> None:
    for _ in range(5):
        log_in(browser, WRONG)
    user.locked_until = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()

    assert log_in(browser, WRONG).status_code == 401
    assert log_in(browser).status_code == 200


def test_logout_ends_login_on_server(browser: TestClient, user: User) -> None:
    response = log_in(browser)
    token = browser.cookies[SESSION_COOKIE]

    assert browser.post(LOGOUT, headers=csrf_headers(response)).status_code == 204

    assert SESSION_COOKIE not in browser.cookies
    browser.cookies.set(SESSION_COOKIE, token)
    assert browser.get(ME).status_code == 401


@pytest.mark.parametrize(
    ("idle", "expected"),
    [(timedelta(hours=7, minutes=59), 200), (timedelta(hours=8), 401)],
)
def test_idle_login_expires(
    browser: TestClient, db: Session, user: User, idle: timedelta, expected: int
) -> None:
    log_in(browser)
    db.scalars(select(UserSession)).one().last_seen_at = datetime.now(UTC) - idle
    db.commit()

    assert browser.get(ME).status_code == expected


def test_use_extends_idle_time(browser: TestClient, db: Session, user: User) -> None:
    log_in(browser)
    session = db.scalars(select(UserSession)).one()
    session.last_seen_at = datetime.now(UTC) - timedelta(hours=7)
    db.commit()

    browser.get(ME)

    assert datetime.now(UTC) - session.last_seen_at < timedelta(minutes=1)


def test_login_expires_after_maximum_time(browser: TestClient, db: Session, user: User) -> None:
    log_in(browser)
    session = db.scalars(select(UserSession)).one()
    remaining = session.expires_at - datetime.now(UTC)
    assert timedelta(days=6, hours=23) < remaining <= timedelta(days=7)

    session.expires_at = datetime.now(UTC)
    db.commit()

    assert browser.get(ME).status_code == 401


def test_login_limits_follow_setting(browser: TestClient, db: Session, user: User) -> None:
    db.add(SystemSetting(key="login_session", value={"idle_hours": 1, "max_days": 30}))
    db.commit()

    assert "Max-Age=2592000" in log_in(browser).headers["set-cookie"]
    db.scalars(select(UserSession)).one().last_seen_at = datetime.now(UTC) - timedelta(hours=1)
    db.commit()
    assert browser.get(ME).status_code == 401


@pytest.mark.parametrize("headers", [{}, {"X-CSRF-Token": "wrong"}])
@pytest.mark.parametrize("path", [LOGOUT, CHANGE])
def test_change_without_csrf_token_is_rejected(
    browser: TestClient, user: User, path: str, headers: dict[str, str]
) -> None:
    log_in(browser)

    response = browser.post(
        path, headers=headers, json={"current_password": CURRENT, "new_password": REPLACEMENT}
    )

    assert response.status_code == 403
    assert response.json()["code"] == "csrf_token_invalid"


def test_csrf_token_of_another_login_is_rejected(
    browser: TestClient, other_browser: TestClient, user: User
) -> None:
    log_in(browser)
    other_login = log_in(other_browser)

    assert browser.post(LOGOUT, headers=csrf_headers(other_login)).status_code == 403


def test_login_from_another_site_form_is_rejected(browser: TestClient, user: User) -> None:
    response = browser.post(
        LOGIN,
        content=f'{{"username": "Tester", "password": "{CURRENT}"}}'.encode(),
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 422


def test_change_password_logs_out_other_devices_only(
    browser: TestClient, other_browser: TestClient, db: Session, user: User
) -> None:
    user.must_change_password = True
    db.commit()
    response = log_in(browser)
    assert log_in(other_browser).status_code == 200

    assert change_password(browser, csrf_headers(response)).status_code == 204

    assert browser.get(ME).json()["must_change_password"] is False
    assert other_browser.get(ME).status_code == 401
    assert log_in(other_browser).status_code == 401
    assert log_in(other_browser, REPLACEMENT).status_code == 200
    assert "修改自己的密碼，並登出其他裝置" in db.scalars(select(AuditLog.message)).all()


@pytest.mark.parametrize(
    ("new", "code"),
    [
        ("x7-short-phras", "password_length_invalid"),
        ("出貨" + "a1b2c3" * 22, "password_length_invalid"),
        ("QwertyuiopAsdfgh", "password_too_common"),
        ("abcdeabcdeabcde", "password_too_common"),
        ("my-TESTER-phrase-2026", "password_contains_username"),
        (CURRENT, "password_unchanged"),
    ],
)
def test_unsuitable_new_password_is_rejected(
    browser: TestClient, user: User, new: str, code: str
) -> None:
    headers = csrf_headers(log_in(browser))

    response = change_password(browser, headers, new=new)

    assert response.status_code == 422
    assert response.json()["code"] == code
    assert response.json()["field"] == "new_password"
    assert log_in(browser).status_code == 200


@pytest.mark.parametrize("length", [15, 128])
def test_password_length_limits_are_inclusive(browser: TestClient, user: User, length: int) -> None:
    headers = csrf_headers(log_in(browser))
    new = "".join(chr(0x4E00 + index) for index in range(length))

    assert change_password(browser, headers, new=new).status_code == 204
    assert log_in(browser, new).status_code == 200


def test_guessing_current_password_locks_account(browser: TestClient, user: User) -> None:
    headers = csrf_headers(log_in(browser))

    responses = [change_password(browser, headers, current=WRONG) for _ in range(5)]

    assert [response.status_code for response in responses] == [422, 422, 422, 422, 429]


def test_invalid_input_is_not_echoed(browser: TestClient, user: User) -> None:
    response = browser.post(LOGIN, json={"password": CURRENT})

    assert response.status_code == 422
    assert response.json() == {
        "code": "invalid_input",
        "message": "資料格式錯誤或缺少必填欄位",
        "field": "username",
    }


def test_null_character_in_username_is_rejected(browser: TestClient, user: User) -> None:
    assert log_in(browser, username="a\x00b").status_code == 422


def post_escaped_json(
    browser: TestClient, path: str, body: dict[str, str], headers: dict[str, str]
) -> Response:
    return browser.post(
        path, headers={"Content-Type": "application/json", **headers}, content=json.dumps(body)
    )


@pytest.mark.parametrize("field", ["current_password", "new_password"])
def test_incomplete_character_in_changed_password_is_rejected(
    browser: TestClient, user: User, field: str
) -> None:
    headers = csrf_headers(log_in(browser))
    passwords = {"current_password": CURRENT, "new_password": REPLACEMENT, field: "\ud800" * 15}

    response = post_escaped_json(browser, CHANGE, passwords, headers)

    assert response.status_code == 422
    assert response.json()["field"] == field


def test_incomplete_character_in_login_password_is_rejected(
    browser: TestClient, user: User
) -> None:
    credentials = {"username": "Tester", "password": "\ud800-phrase"}

    response = post_escaped_json(browser, LOGIN, credentials, {})

    assert response.status_code == 422
    assert response.json()["field"] == "password"


def test_long_device_name_is_shortened(browser: TestClient, db: Session, user: User) -> None:
    browser.headers["User-Agent"] = "a" * 301

    log_in(browser)

    assert db.scalars(select(UserSession.device_label)).one() == "a" * 300


def test_database_error_does_not_contain_password_hash(db: Session, user: User) -> None:
    password_hash = user.password_hash
    db.add(
        User(
            username=user.username,
            display_name="重複帳號",
            password_hash=password_hash,
            role_id=user.role_id,
        )
    )

    with pytest.raises(IntegrityError) as error:
        db.flush()

    assert password_hash not in str(error.value)


def test_passwords_and_tokens_are_not_stored_or_logged(
    browser: TestClient, db: Session, user: User, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    response = log_in(browser)
    token = browser.cookies[SESSION_COOKIE]
    log_in(browser, WRONG)
    change_password(browser, csrf_headers(response))
    log_in(browser, REPLACEMENT)

    stored = "".join(
        str(row)
        for table in ("users", "user_sessions", "audit_logs")
        for row in db.execute(text(f"SELECT * FROM {table}"))  # noqa: S608  固定的資料表名稱
    )

    for secret in (CURRENT, REPLACEMENT, WRONG, token):
        assert secret not in stored
        assert secret not in caplog.text
    assert user.password_hash not in caplog.text


def test_every_api_except_public_ones_requires_login(browser: TestClient) -> None:
    apis = {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }
    assert apis > PUBLIC_APIS

    for method, path in apis - PUBLIC_APIS:
        response = browser.request(method, path.replace("{", "").replace("}", ""), json={})
        assert response.status_code == 401, f"{method} {path} 沒有檢查登入"


def test_no_api_returns_sensitive_fields() -> None:
    sensitive_words = ("password_hash", "token_hash")
    schemas = app.openapi()["components"]["schemas"]
    fields = {field for schema in schemas.values() for field in schema.get("properties", {})}

    assert [field for field in fields if any(word in field for word in sensitive_words)] == []


@pytest.fixture
def parts_browser(db: Session) -> Iterator[TestClient]:
    parts_app = FastAPI()
    register_error_handlers(parts_app)
    parts_app.include_router(app.router)

    @parts_app.get("/parts")
    def view_parts(
        login: Annotated[CurrentLogin, Depends(require_permission("parts.view"))],
    ) -> str:
        return login.user.username

    with client_for(parts_app, db) as test_client:
        yield test_client


def test_permission_is_required(parts_browser: TestClient, db: Session, user: User) -> None:
    log_in(parts_browser)
    denied = parts_browser.get("/parts")
    assert denied.status_code == 403
    assert denied.json()["code"] == "permission_denied"

    db.add(RolePermission(role_id=user.role_id, permission="parts.view"))
    db.commit()

    assert parts_browser.get("/parts").status_code == 200
    assert parts_browser.get(ME).json()["permissions"] == ["parts.view"]


def test_admin_has_all_permissions(parts_browser: TestClient, db: Session, user: User) -> None:
    user.role_id = db.scalars(select(Role.id).where(Role.code == "admin")).one()
    db.commit()
    log_in(parts_browser)

    assert parts_browser.get("/parts").status_code == 200


def test_password_must_be_changed_before_using_other_apis(
    parts_browser: TestClient, db: Session, user: User
) -> None:
    db.add(RolePermission(role_id=user.role_id, permission="parts.view"))
    user.must_change_password = True
    db.commit()
    response = log_in(parts_browser)

    assert parts_browser.get("/parts").json()["code"] == "password_change_required"

    change_password(parts_browser, csrf_headers(response))
    assert parts_browser.get("/parts").status_code == 200
