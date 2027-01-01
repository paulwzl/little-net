from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.db import get_db, get_engine
from app.main import app
from app.models import AuditLog, Role, User, UserSession
from app.services import auth
from app.services.audit_logs import RequestSource
from app.services.passwords import hash_password

LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
CHANGE = "/api/v1/auth/change-password"
USERS = "/api/v1/users"
AUDIT_LOGS = "/api/v1/audit-logs"

ORIGINAL = "操作紀錄-original-phrase"
WRONG = "操作紀錄-wrong-phrase"
SOURCE = RequestSource("Test Browser", "192.0.2.1")


def new_user(db: Session, username: str, role_code: str = "admin") -> User:
    role = db.scalars(select(Role).where(Role.code == role_code)).one()
    user = User(
        username=username,
        display_name="測試人員",
        password_hash=hash_password(ORIGINAL),
        role_id=role.id,
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def open_browser(db: Session) -> Iterator[Callable[..., TestClient]]:
    def open_from(device: str = "Test Browser", ip_address: str = "192.0.2.1") -> TestClient:
        return TestClient(
            app,
            base_url="https://testserver",
            headers={"User-Agent": device},
            client=(ip_address, 50000),
        )

    app.dependency_overrides[get_db] = lambda: db
    yield open_from
    app.dependency_overrides.clear()


def log_in(browser: TestClient, username: str, password: str = ORIGINAL) -> Response:
    response = browser.post(LOGIN, json={"username": username, "password": password})
    if response.status_code == 200:
        browser.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return response


@pytest.fixture
def admin(db: Session) -> User:
    return new_user(db, "boss")


@pytest.fixture
def browser(open_browser: Callable[..., TestClient], admin: User) -> TestClient:
    admin_browser = open_browser("Windows Chrome", "192.0.2.10")
    log_in(admin_browser, "boss")
    return admin_browser


def messages(browser: TestClient, **filters: str) -> list[str]:
    response = browser.get(AUDIT_LOGS, params=filters)
    assert response.status_code == 200
    return [item["message"] for item in response.json()["items"]]


def add_log(db: Session, message: str, created_at: datetime, entity_type: str = "users") -> None:
    db.add(AuditLog(entity_type=entity_type, message=message, created_at=created_at))
    db.commit()


def test_only_admin_can_view_logs(open_browser: Callable[..., TestClient], db: Session) -> None:
    new_user(db, "keeper", "warehouse")
    browser = open_browser()
    log_in(browser, "keeper")

    assert browser.get(AUDIT_LOGS).json()["code"] == "permission_denied"


def test_actions_of_same_account_can_be_told_apart_by_device(
    browser: TestClient, open_browser: Callable[..., TestClient], db: Session, admin: User
) -> None:
    other = open_browser("Android Chrome", "198.51.100.7")
    log_in(other, "boss")
    user = new_user(db, "helper")

    other.patch(f"{USERS}/{user.id}", json={"display_name": "被改的姓名"})
    other.post(LOGOUT)

    changed, logged_in = browser.get(AUDIT_LOGS).json()["items"][1:3]
    session_id = db.scalars(select(UserSession.id).order_by(UserSession.id.desc())).first()
    login_log = db.get_one(AuditLog, logged_in["id"])
    assert (login_log.entity_type, login_log.entity_id) == ("user_sessions", session_id)
    for log in (changed, logged_in):
        assert log["username"] == "boss"
        assert log["display_name"] == "測試人員"
        assert log["device_label"] == "Android Chrome"
        assert log["ip_address"] == "198.51.100.7"
        assert log["session_id"] == session_id
    assert changed["entity_type"] == "users"
    assert changed["changes"] == {"display_name": {"old": "測試人員", "new": "被改的姓名"}}
    assert logged_in["entity_type"] == "user_sessions"
    assert messages(browser) == [
        "帳號 boss 登出",
        "修改使用者 helper 的姓名",
        "帳號 boss 登入",
        "帳號 boss 登入",
    ]


def test_same_login_used_elsewhere_is_recorded_with_actual_source(
    browser: TestClient, open_browser: Callable[..., TestClient], db: Session
) -> None:
    user = new_user(db, "helper")
    elsewhere = open_browser("Copied Browser", "198.51.100.99")
    elsewhere.cookies.update(browser.cookies)
    elsewhere.headers["X-CSRF-Token"] = browser.headers["X-CSRF-Token"]

    elsewhere.patch(f"{USERS}/{user.id}", json={"display_name": "被改的姓名"})

    changed, logged_in = browser.get(AUDIT_LOGS).json()["items"]
    assert (changed["device_label"], changed["ip_address"]) == ("Copied Browser", "198.51.100.99")
    assert (logged_in["device_label"], logged_in["ip_address"]) == ("Windows Chrome", "192.0.2.10")
    assert changed["session_id"] == logged_in["session_id"]


def test_lock_is_recorded_with_device(
    browser: TestClient, open_browser: Callable[..., TestClient], db: Session
) -> None:
    new_user(db, "helper")
    visitor = open_browser("Unknown Phone", "203.0.113.5")
    for _ in range(5):
        log_in(visitor, "helper", WRONG)

    log = browser.get(AUDIT_LOGS).json()["items"][0]

    assert log["message"] == "帳號 helper 密碼連續錯誤 5 次，暫時鎖定"
    assert (log["device_label"], log["ip_address"]) == ("Unknown Phone", "203.0.113.5")


def test_failed_logins_record_device_without_operator(
    browser: TestClient, open_browser: Callable[..., TestClient], db: Session
) -> None:
    user = new_user(db, "helper")
    visitor = open_browser("Unknown Phone", "203.0.113.5")
    log_in(visitor, "HELPER", WRONG)
    log_in(visitor, "nobody", WRONG)
    user.must_change_password = True
    user.temporary_password_expires_at = datetime.now(UTC)
    db.commit()
    log_in(visitor, "helper")
    user.is_active = False
    db.commit()
    log_in(visitor, "helper")

    logs = browser.get(AUDIT_LOGS, params={"search": "203.0.113.5"}).json()["items"]

    assert [log["message"] for log in logs] == [
        "帳號 helper 登入失敗：帳號已停用",
        "帳號 helper 登入失敗：臨時密碼已過期",
        "帳號 helper 登入失敗：密碼錯誤",
    ]
    for log in logs:
        assert log["username"] is None
        assert log["session_id"] is None
        assert log["device_label"] == "Unknown Phone"


def test_wrong_current_password_is_recorded_with_operator(browser: TestClient) -> None:
    browser.post(CHANGE, json={"current_password": WRONG, "new_password": WRONG})

    log = browser.get(AUDIT_LOGS).json()["items"][0]

    assert log["message"] == "帳號 boss 修改密碼時，目前的密碼輸入錯誤"
    assert log["username"] == "boss"
    assert log["ip_address"] == "192.0.2.10"


def test_logs_can_be_searched_and_filtered(browser: TestClient, db: Session) -> None:
    now = datetime.now(UTC)
    add_log(db, "修改 100% 的設定", now)

    assert messages(browser, search="100%") == ["修改 100% 的設定"]
    assert messages(browser, search="%%") == []
    browser.post(CHANGE, json={"current_password": ORIGINAL, "new_password": WRONG})
    assert messages(browser, search="BOSS", entity_type="users") == [
        "修改自己的密碼，並登出其他裝置"
    ]
    assert messages(browser, search="測試人員", entity_type="user_sessions") == ["帳號 boss 登入"]
    assert messages(browser, search="192.0.2.10")[-1] == "帳號 boss 登入"
    assert messages(browser, entity_type="users")[-1] == "修改 100% 的設定"
    assert messages(browser, entity_type="user_sessions") == ["帳號 boss 登入"]


def test_dates_follow_system_time_zone_and_include_both_ends(
    browser: TestClient, db: Session
) -> None:
    for message, utc_time in (
        ("前一天最後", datetime(2026, 3, 1, 15, 59, 59, tzinfo=UTC)),
        ("第一天開始", datetime(2026, 3, 1, 16, 0, tzinfo=UTC)),
        ("最後一天最後", datetime(2026, 3, 3, 15, 59, 59, tzinfo=UTC)),
        ("後一天開始", datetime(2026, 3, 3, 16, 0, tzinfo=UTC)),
    ):
        add_log(db, message, utc_time)

    assert messages(browser, date_from="2026-03-02", date_to="2026-03-03") == [
        "最後一天最後",
        "第一天開始",
    ]
    assert messages(browser, date_to="2026-03-01") == ["前一天最後"]
    assert messages(browser, date_from="2999-12-31", date_to="2999-12-31") == []


def test_start_date_after_end_date_is_rejected(browser: TestClient) -> None:
    query = {"date_from": "2026-03-02", "date_to": "2026-03-01"}

    assert browser.get(AUDIT_LOGS, params=query).json()["code"] == "date_range_invalid"


def test_newest_logs_come_first_and_are_paged(browser: TestClient, db: Session) -> None:
    now = datetime.now(UTC)
    add_log(db, "先寫入", now)
    add_log(db, "等待鎖定後才寫入", now - timedelta(seconds=1))

    second_page = browser.get(AUDIT_LOGS, params={"page": 2, "page_size": 2}).json()

    assert messages(browser) == ["等待鎖定後才寫入", "先寫入", "帳號 boss 登入"]
    assert second_page["total"] == 3
    assert [item["message"] for item in second_page["items"]] == ["帳號 boss 登入"]


@pytest.mark.parametrize(
    "query",
    [
        "date_from=2026-02-30",
        "date_from=0001-01-01",
        "date_to=9999-12-31",
        "entity_type=unknown",
        "search=%00",
        "page=0",
    ],
)
def test_invalid_query_is_rejected(browser: TestClient, query: str) -> None:
    assert browser.get(f"{AUDIT_LOGS}?{query}").status_code == 422


@pytest.mark.parametrize(
    "statement",
    ["UPDATE audit_logs SET message = '已竄改'", "DELETE FROM audit_logs", "TRUNCATE audit_logs"],
)
def test_logs_cannot_be_changed_or_deleted(db: Session, statement: str) -> None:
    add_log(db, "原本的內容", datetime.now(UTC))

    with pytest.raises(DBAPIError, match="append-only"), db.begin_nested():
        db.execute(text(statement))

    assert db.scalars(select(AuditLog.message)).all() == ["原本的內容"]


def test_repeated_logout_is_recorded_once(
    delete_committed_users: Callable[[list[int]], None],
) -> None:
    with Session(get_engine()) as db:
        user = new_user(db, "committed")
        user_id = user.id
        token = auth.log_in(db, "committed", ORIGINAL, SOURCE).token

    def log_out() -> None:
        with Session(get_engine()) as db:
            login = auth.find_login(db, token, SOURCE)
            ready.append(login)
            auth.log_out(db, login)

    ready: list[object] = []
    try:
        with ThreadPoolExecutor(2) as pool, Session(get_engine()) as db:
            db.scalars(
                select(UserSession).where(UserSession.user_id == user_id).with_for_update()
            ).one()
            waiting = [pool.submit(log_out) for _ in range(2)]
            assert len(wait(waiting, timeout=0.5).not_done) == 2
            assert len(ready) == 2
            db.rollback()
            for result in waiting:
                result.result()

        with Session(get_engine()) as db:
            logs = db.scalars(select(AuditLog.message).order_by(AuditLog.id)).all()
        assert logs == ["帳號 committed 登入", "帳號 committed 登出"]
    finally:
        delete_committed_users([user_id])
