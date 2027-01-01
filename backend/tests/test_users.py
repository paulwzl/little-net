import logging
import re
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db import get_db, get_engine
from app.main import app
from app.models import AuditLog, Role, User, UserSession
from app.services import auth, user_sessions, users
from app.services.admin_accounts import reset_admin_password
from app.services.admin_changes import begin_admin_change
from app.services.audit_logs import AuditActor, AuditedEntity, RequestSource, add_audit_log
from app.services.auth import CurrentLogin, revoke_sessions
from app.services.errors import NotAuthenticatedError, NotFoundError
from app.services.passwords import hash_password

LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
CHANGE = "/api/v1/auth/change-password"
USERS = "/api/v1/users"
SESSIONS = "/api/v1/user-sessions"

ORIGINAL = "管理後台-original-phrase"
CHOSEN = "自己選的-original-phrase"
SOURCE = RequestSource("Test Browser", "192.0.2.1")


def new_user(db: Session, username: str, role_code: str = "admin", **values: object) -> User:
    role = db.scalars(select(Role).where(Role.code == role_code)).one()
    user = User(
        username=username,
        display_name=f"{username} 的姓名",
        password_hash=hash_password(ORIGINAL),
        role_id=role.id,
        **values,
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def admin(db: Session) -> User:
    return new_user(db, "boss")


@pytest.fixture
def open_browser(db: Session) -> Iterator[Callable[[], TestClient]]:
    app.dependency_overrides[get_db] = lambda: db
    yield lambda: TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


def log_in(browser: TestClient, username: str, password: str = ORIGINAL) -> Response:
    response = browser.post(LOGIN, json={"username": username, "password": password})
    if response.status_code == 200:
        browser.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return response


@pytest.fixture
def admin_browser(open_browser: Callable[[], TestClient], admin: User) -> TestClient:
    browser = open_browser()
    assert log_in(browser, "boss").status_code == 200
    return browser


def create(browser: TestClient, username: str = "newcomer", name: str = "新同事") -> Response:
    return browser.post(USERS, json={"username": username, "display_name": name})


def listed(browser: TestClient, **filters: object) -> list[str]:
    response = browser.get(USERS, params={key: str(value) for key, value in filters.items()})
    return [item["username"] for item in response.json()["items"]]


def status_of(browser: TestClient, username: str) -> str:
    items = browser.get(USERS, params={"search": username}).json()["items"]
    return str(items[0]["status"])


def audit_logs(db: Session, user: User) -> list[tuple[int | None, str]]:
    rows = db.execute(
        select(AuditLog.user_id, AuditLog.message)
        .where(AuditLog.entity_type == "users", AuditLog.entity_id == user.id)
        .order_by(AuditLog.id)
    )
    return [(actor_id, message) for actor_id, message in rows]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", USERS),
        ("POST", USERS),
        ("PATCH", f"{USERS}/1"),
        ("POST", f"{USERS}/1/reset-password"),
        ("POST", f"{USERS}/1/unlock"),
        ("GET", SESSIONS),
        ("DELETE", f"{SESSIONS}/1"),
    ],
)
def test_only_admin_can_use_admin_apis(
    open_browser: Callable[[], TestClient], db: Session, method: str, path: str
) -> None:
    new_user(db, "keeper", "warehouse")
    browser = open_browser()
    log_in(browser, "keeper")

    response = browser.request(
        method, path, json={"username": "newcomer", "display_name": "新同事"}
    )

    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"


def test_change_without_csrf_token_is_rejected(admin_browser: TestClient) -> None:
    del admin_browser.headers["X-CSRF-Token"]

    assert create(admin_browser).json()["code"] == "csrf_token_invalid"
    assert listed(admin_browser) == ["boss"]


def test_new_user_logs_in_with_temporary_password_and_must_change_it(
    admin_browser: TestClient, open_browser: Callable[[], TestClient], db: Session, admin: User
) -> None:
    response = create(admin_browser, " New.Comer-1 ", " 新同事 ")

    assert response.status_code == 201
    body = response.json()
    password = body["temporary_password"]
    assert re.fullmatch(r"([a-hjkmnp-z2-9]{4}-){3}[a-hjkmnp-z2-9]{4}", password)
    user = db.get_one(User, body["user"].pop("id"))
    assert audit_logs(db, user) == [(admin.id, "新增使用者 New.Comer-1")]
    assert body["user"] == {
        "username": "New.Comer-1",
        "display_name": "新同事",
        "role_name": "系統管理員",
        "is_active": True,
        "status": "password_change_required",
        "last_login_at": None,
    }

    browser = open_browser()
    assert log_in(browser, "new.comer-1", password).json()["must_change_password"] is True
    assert browser.get(USERS).json()["code"] == "password_change_required"
    changed = browser.post(CHANGE, json={"current_password": password, "new_password": CHOSEN})
    assert changed.status_code == 204
    assert browser.get(USERS).status_code == 200
    assert status_of(browser, "New.Comer-1") == "active"


def test_temporary_passwords_are_different(admin_browser: TestClient) -> None:
    passwords = {
        create(admin_browser, f"newcomer{number}").json()["temporary_password"]
        for number in range(3)
    }

    assert len(passwords) == 3


@pytest.mark.parametrize(
    ("remaining", "allowed"), [(timedelta(minutes=1), True), (timedelta(0), False)]
)
def test_temporary_password_expires(
    admin_browser: TestClient,
    open_browser: Callable[[], TestClient],
    db: Session,
    remaining: timedelta,
    allowed: bool,
) -> None:
    password = create(admin_browser).json()["temporary_password"]
    user = db.scalars(select(User).where(User.username == "newcomer")).one()
    expires_at = user.temporary_password_expires_at
    assert expires_at is not None
    assert timedelta(days=6, hours=23) < expires_at - datetime.now(UTC) <= timedelta(days=7)
    early_browser = open_browser()
    log_in(early_browser, "newcomer", password)
    user.temporary_password_expires_at = datetime.now(UTC) + remaining
    db.commit()

    response = log_in(open_browser(), "newcomer", password)

    if allowed:
        assert response.status_code == 200
        assert early_browser.get(ME).status_code == 200
    else:
        assert response.status_code == 401
        assert response.json()["code"] == "temporary_password_expired"
        assert early_browser.get(ME).status_code == 401
        assert log_in(open_browser(), "newcomer", CHOSEN).json()["code"] == "login_failed"
        assert status_of(admin_browser, "newcomer") == "temporary_password_expired"


def test_changed_password_does_not_expire(
    admin_browser: TestClient, open_browser: Callable[[], TestClient], db: Session
) -> None:
    password = create(admin_browser).json()["temporary_password"]
    browser = open_browser()
    log_in(browser, "newcomer", password)
    browser.post(CHANGE, json={"current_password": password, "new_password": CHOSEN})

    user = db.scalars(select(User).where(User.username == "newcomer")).one()

    assert user.temporary_password_expires_at is None


@pytest.mark.parametrize("username", ["Boss", "BOSS"])
def test_username_in_use_is_rejected(admin_browser: TestClient, username: str) -> None:
    response = create(admin_browser, username)

    assert response.status_code == 409
    assert response.json()["code"] == "username_duplicated"
    assert response.json()["field"] == "username"
    assert listed(admin_browser) == ["boss"]


@pytest.mark.parametrize(
    ("username", "status_code"),
    [
        ("ab", 422),
        ("abc", 201),
        ("a" * 30, 201),
        ("a" * 31, 422),
        ("has space", 422),
        ("使用者", 422),
        ("name@site", 422),
        ("null\x00name", 422),
    ],
)
def test_username_format(admin_browser: TestClient, username: str, status_code: int) -> None:
    assert create(admin_browser, username).status_code == status_code


@pytest.mark.parametrize(
    ("name", "status_code"),
    [
        ("", 422),
        ("   ", 422),
        ("名" * 50, 201),
        ("名" * 51, 422),
        ("空\x00字元", 422),
        ("\u200b", 422),
        ("換\n行", 422),
        ("王\u3000小明", 201),
    ],
)
def test_display_name_format(admin_browser: TestClient, name: str, status_code: int) -> None:
    assert create(admin_browser, name=name).status_code == status_code


def test_incomplete_character_is_rejected(admin_browser: TestClient) -> None:
    response = admin_browser.post(
        USERS,
        content=b'{"username": "newcomer", "display_name": "\\ud800"}',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_list_can_be_searched_filtered_and_paged(admin_browser: TestClient, db: Session) -> None:
    new_user(db, "under_score")
    new_user(db, "former", is_active=False)

    assert listed(admin_browser) == ["boss", "under_score", "former"]
    assert listed(admin_browser, search="BOSS") == ["boss"]
    assert listed(admin_browser, search="former 的") == ["former"]
    assert listed(admin_browser, search="_") == ["under_score"]
    assert listed(admin_browser, search="%") == []
    assert listed(admin_browser, is_active=True) == ["boss", "under_score"]
    assert listed(admin_browser, is_active=False) == ["former"]

    second_page = admin_browser.get(USERS, params={"page": 2, "page_size": 2}).json()
    assert second_page["total"] == 3
    assert [item["username"] for item in second_page["items"]] == ["former"]


@pytest.mark.parametrize(
    "query", ["page=0", "page_size=0", "page_size=201", "page=99999999999999999999", "search=%00"]
)
def test_invalid_list_query_is_rejected(admin_browser: TestClient, query: str) -> None:
    assert admin_browser.get(f"{USERS}?{query}").status_code == 422


def test_name_can_be_changed(admin_browser: TestClient, db: Session) -> None:
    user = new_user(db, "helper")

    response = admin_browser.patch(f"{USERS}/{user.id}", json={"display_name": "新的姓名"})
    admin_browser.patch(f"{USERS}/{user.id}", json={"display_name": "新的姓名"})

    assert response.json()["display_name"] == "新的姓名"
    logs = db.scalars(select(AuditLog).where(AuditLog.entity_id == user.id)).all()
    assert [log.message for log in logs] == ["修改使用者 helper 的姓名"]
    assert logs[0].changes == {"display_name": {"old": "helper 的姓名", "new": "新的姓名"}}


def test_disabled_user_is_logged_out_until_enabled_again(
    admin_browser: TestClient,
    open_browser: Callable[[], TestClient],
    db: Session,
    admin: User,
) -> None:
    user = new_user(db, "helper")
    browser = open_browser()
    log_in(browser, "helper")

    response = admin_browser.patch(f"{USERS}/{user.id}", json={"is_active": False})

    assert response.json()["status"] == "disabled"
    assert browser.get(ME).status_code == 401
    assert log_in(open_browser(), "helper").json()["code"] == "login_failed"

    admin_browser.patch(f"{USERS}/{user.id}", json={"is_active": True})

    assert browser.get(ME).status_code == 401
    assert log_in(browser, "helper").status_code == 200
    assert audit_logs(db, user) == [
        (admin.id, "停用使用者 helper，並登出所有裝置"),
        (admin.id, "重新啟用使用者 helper"),
    ]


def test_own_account_cannot_be_disabled_or_reset(
    admin_browser: TestClient, db: Session, admin: User
) -> None:
    new_user(db, "helper")

    disabled = admin_browser.patch(
        f"{USERS}/{admin.id}", json={"display_name": "改名", "is_active": False}
    )
    db.rollback()
    reset = admin_browser.post(f"{USERS}/{admin.id}/reset-password")

    assert (disabled.status_code, disabled.json()["code"]) == (409, "own_account_disable")
    assert (reset.status_code, reset.json()["code"]) == (409, "own_password_reset")
    assert admin_browser.get(ME).json()["display_name"] == "boss 的姓名"


def test_reset_password_replaces_password_unlocks_and_logs_out(
    admin_browser: TestClient, open_browser: Callable[[], TestClient], db: Session, admin: User
) -> None:
    user = new_user(db, "helper")
    browser = open_browser()
    log_in(browser, "helper")
    user.failed_login_count = 4
    user.locked_until = datetime.now(UTC) + timedelta(minutes=15)
    user.temporary_password_expires_at = datetime.now(UTC)
    db.commit()

    response = admin_browser.post(f"{USERS}/{user.id}/reset-password")

    password = response.json()["temporary_password"]
    assert response.json()["user"]["status"] == "password_change_required"
    assert browser.get(ME).status_code == 401
    assert log_in(browser, "helper").json()["code"] == "login_failed"
    assert log_in(browser, "helper", password).json()["must_change_password"] is True
    assert audit_logs(db, user) == [(admin.id, "重設使用者 helper 的密碼，並登出所有裝置")]


def test_locked_user_can_be_unlocked(
    admin_browser: TestClient, open_browser: Callable[[], TestClient], db: Session, admin: User
) -> None:
    user = new_user(db, "helper")
    browser = open_browser()
    for _ in range(5):
        log_in(browser, "helper", CHOSEN)
    assert log_in(browser, "helper").status_code == 429
    assert status_of(admin_browser, "helper") == "locked"

    for _ in range(2):
        assert admin_browser.post(f"{USERS}/{user.id}/unlock").status_code == 204

    assert log_in(browser, "helper", CHOSEN).status_code == 401
    assert log_in(browser, "helper").status_code == 200
    assert audit_logs(db, user) == [(admin.id, "解除使用者 helper 的登入鎖定")]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("PATCH", "/users/999999999"),
        ("POST", "/users/999999999/reset-password"),
        ("POST", "/users/999999999/unlock"),
        ("DELETE", "/user-sessions/999999999"),
    ],
)
def test_missing_record_is_reported(admin_browser: TestClient, method: str, path: str) -> None:
    assert admin_browser.request(method, f"/api/v1{path}", json={}).status_code == 404


def test_too_large_id_is_rejected(admin_browser: TestClient) -> None:
    assert admin_browser.patch(f"{USERS}/{2**63}", json={}).status_code == 422


def test_temporary_password_is_not_stored_or_logged(
    admin_browser: TestClient, db: Session, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    created = create(admin_browser).json()
    reset = admin_browser.post(f"{USERS}/{created['user']['id']}/reset-password").json()

    stored = "".join(
        str(row)
        for table in ("users", "audit_logs")
        for row in db.execute(text(f"SELECT * FROM {table}"))  # noqa: S608  固定的資料表名稱
    )

    for password in (created["temporary_password"], reset["temporary_password"]):
        assert password not in stored
        assert password not in caplog.text


def test_sessions_list_only_shows_active_devices(
    admin_browser: TestClient, open_browser: Callable[[], TestClient], db: Session, admin: User
) -> None:
    user = new_user(db, "helper")
    for _ in range(5):
        log_in(open_browser(), "helper")
    sessions = db.scalars(
        select(UserSession).where(UserSession.user_id == user.id).order_by(UserSession.id)
    ).all()
    sessions[0].revoked_at = datetime.now(UTC)
    sessions[1].expires_at = datetime.now(UTC)
    sessions[2].last_seen_at = datetime.now(UTC) - timedelta(hours=9)
    sessions[3].last_seen_at = datetime.now(UTC) - timedelta(hours=2)
    sessions[4].last_seen_at = datetime.now(UTC) - timedelta(hours=1)
    active_ids = [sessions[4].id, sessions[3].id]
    disabled = new_user(db, "former")
    log_in(open_browser(), "former")
    disabled.is_active = False
    expired = new_user(db, "late", must_change_password=True)
    log_in(open_browser(), "late")
    expired.temporary_password_expires_at = datetime.now(UTC)
    db.commit()

    body = admin_browser.get(SESSIONS).json()

    assert body["total"] == 3
    current, *others = body["items"]
    assert (current["user_id"], current["is_current"]) == (admin.id, True)
    assert [(item["id"], item["is_current"]) for item in others] == [
        (session_id, False) for session_id in active_ids
    ]
    assert body["items"][0].keys() == {
        "id",
        "user_id",
        "username",
        "display_name",
        "device_label",
        "ip_address",
        "created_at",
        "last_seen_at",
        "is_current",
    }
    assert len(admin_browser.get(SESSIONS, params={"page": 2, "page_size": 1}).json()["items"]) == 1


def test_one_device_can_be_logged_out(
    admin_browser: TestClient, open_browser: Callable[[], TestClient], db: Session, admin: User
) -> None:
    user = new_user(db, "helper")
    lost, kept = open_browser(), open_browser()
    log_in(lost, "helper")
    log_in(kept, "helper")
    lost_id = db.scalars(
        select(UserSession.id).where(UserSession.user_id == user.id).order_by(UserSession.id)
    ).first()

    assert admin_browser.delete(f"{SESSIONS}/{lost_id}").status_code == 204

    assert lost.get(ME).status_code == 401
    assert kept.get(ME).status_code == 200
    assert admin_browser.delete(f"{SESSIONS}/{lost_id}").status_code == 404
    message = f"強制登出使用者 helper 的裝置（登入編號 {lost_id}）"
    log = db.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
    assert log is not None
    assert (log.user_id, log.entity_type, log.entity_id, log.message) == (
        admin.id,
        "user_sessions",
        lost_id,
        message,
    )


def test_current_device_cannot_be_logged_out_from_list(admin_browser: TestClient) -> None:
    current = admin_browser.get(SESSIONS).json()["items"][0]["id"]

    response = admin_browser.delete(f"{SESSIONS}/{current}")

    assert (response.status_code, response.json()["code"]) == (409, "current_session")
    assert admin_browser.get(ME).status_code == 200


@pytest.fixture
def committed_logins(
    delete_committed_users: Callable[[list[int]], None],
) -> Iterator[list[CurrentLogin]]:
    with Session(get_engine(), expire_on_commit=False) as db:
        logins = []
        for number in range(2):
            user = new_user(db, f"committed{number}")
            session = UserSession(
                user_id=user.id,
                token_hash=f"placeholder{number}",
                last_seen_at=datetime.now(UTC),
                expires_at=datetime.now(UTC) + timedelta(days=1),
            )
            db.add(session)
            db.commit()
            logins.append(
                CurrentLogin(
                    user,
                    db.get_one(Role, user.role_id),
                    session,
                    frozenset(),
                    "",
                    AuditActor(user.id, session.id, SOURCE),
                )
            )
        db.expunge_all()
    yield logins
    ids = [login.user.id for login in logins]
    delete_committed_users(ids)


@pytest.mark.parametrize(
    "change",
    [
        lambda db, actor, target: users.create_user(db, actor, "newcomer", "新同事"),
        lambda db, actor, target: users.update_user(
            db, actor, target.user.id, display_name="新的姓名", is_active=False
        ),
        lambda db, actor, target: users.reset_password(db, actor, target.user.id),
        lambda db, actor, target: users.unlock_user(db, actor, target.user.id),
        lambda db, actor, target: user_sessions.end_session(db, actor, target.session.id),
    ],
    ids=["create", "update", "reset", "unlock", "end_session"],
)
def test_admin_disabled_while_waiting_cannot_finish_change(
    committed_logins: list[CurrentLogin], change: Callable[..., object]
) -> None:
    disabled_admin, other_admin = committed_logins

    def try_change() -> object:
        with Session(get_engine()) as db:
            return change(db, disabled_admin, other_admin)

    with ThreadPoolExecutor(1) as pool, Session(get_engine()) as db:
        begin_admin_change(db, other_admin)
        waiting = pool.submit(try_change)
        assert wait([waiting], timeout=0.5).not_done, "沒有等待另一位系統管理員完成修改"
        db.get_one(User, disabled_admin.user.id).is_active = False
        db.commit()

        with pytest.raises(NotAuthenticatedError):
            waiting.result()

    with Session(get_engine()) as db:
        assert db.get_one(User, other_admin.user.id).is_active
        assert db.scalar(select(User).where(User.username == "newcomer")) is None


def test_reset_clears_failed_login_that_finishes_first(
    committed_logins: list[CurrentLogin],
) -> None:
    admin_login, target_login = committed_logins

    def reset() -> None:
        with Session(get_engine()) as db:
            users.reset_password(db, admin_login, target_login.user.id)

    with ThreadPoolExecutor(1) as pool, Session(get_engine()) as db:
        target = db.get_one(User, target_login.user.id, with_for_update=True)
        waiting = pool.submit(reset)
        assert wait([waiting], timeout=0.5).not_done
        target.failed_login_count = 4
        db.commit()
        waiting.result()

    with Session(get_engine()) as db:
        assert db.get_one(User, target_login.user.id).failed_login_count == 0


def test_own_device_can_be_logged_out_while_changing_password(
    committed_logins: list[CurrentLogin],
) -> None:
    login, _ = committed_logins
    with Session(get_engine()) as db:
        other_device = UserSession(
            user_id=login.user.id,
            token_hash="other-device",  # noqa: S106  測試用文字，不是密碼
            last_seen_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
        db.add(other_device)
        db.commit()
        other_device_id = other_device.id

    def log_out_other_device() -> None:
        with Session(get_engine()) as db:
            user_sessions.end_session(db, login, other_device_id)

    with ThreadPoolExecutor(1) as pool, Session(get_engine()) as db:
        user = db.get_one(User, login.user.id, with_for_update=True)
        waiting = pool.submit(log_out_other_device)
        assert wait([waiting], timeout=0.5).not_done
        revoke_sessions(db, user, UserSession.id != login.session.id)
        db.commit()

        with pytest.raises(NotFoundError):
            waiting.result()


@pytest.mark.parametrize(
    "operation",
    [
        lambda db, own, admin, target: auth.log_in(db, target.user.username, ORIGINAL, SOURCE),
        lambda db, own, admin, target: auth.log_out(db, own),
        lambda db, own, admin, target: auth.change_password(db, own, ORIGINAL, CHOSEN),
        lambda db, own, admin, target: users.update_user(
            db, admin, target.user.id, display_name=None, is_active=False
        ),
        lambda db, own, admin, target: user_sessions.end_session(db, admin, target.session.id),
        lambda db, own, admin, target: reset_admin_password(db, target.user.username, CHOSEN),
    ],
    ids=["log_in", "log_out", "change_password", "update_user", "end_session", "command"],
)
def test_operation_does_not_wait_for_audit_log_being_added(
    committed_logins: list[CurrentLogin], operation: Callable[..., object]
) -> None:
    """新增操作紀錄時，資料庫會鎖住相關的使用者和登入；如果其他操作須等待，就可能互相卡死。"""
    admin_login, target_login = committed_logins
    with Session(get_engine()) as adding_log, Session(get_engine()) as db:
        own_login = auth.log_in(db, target_login.user.username, ORIGINAL, SOURCE).current
        add_audit_log(adding_log, own_login.actor, AuditedEntity.USERS, None, "其他操作")
        adding_log.flush()
        db.execute(text("SET LOCAL lock_timeout = '1s'"))

        operation(db, own_login, admin_login, target_login)
