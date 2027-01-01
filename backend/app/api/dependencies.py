from collections.abc import Callable
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import auth
from app.services.audit_logs import RequestSource
from app.services.auth import CurrentLogin

SESSION_COOKIE = "little_net_session"
READ_ONLY_METHODS = {"GET", "HEAD", "OPTIONS"}
DEVICE_LABEL_MAX_LENGTH = 300

DbSession = Annotated[Session, Depends(get_db)]


def get_request_source(request: Request) -> RequestSource:
    return RequestSource(
        device_label=request.headers.get("user-agent", "")[:DEVICE_LABEL_MAX_LENGTH] or None,
        ip_address=request.client.host if request.client else None,
    )


Source = Annotated[RequestSource, Depends(get_request_source)]


def get_login_before_password_change(
    request: Request,
    db: DbSession,
    source: Source,
    session_token: Annotated[
        str | None, Cookie(alias=SESSION_COOKIE, include_in_schema=False)
    ] = None,
    x_csrf_token: Annotated[str | None, Header()] = None,
) -> CurrentLogin:
    login = auth.find_login(db, session_token, source)
    if request.method not in READ_ONLY_METHODS:
        auth.ensure_csrf_token(login, x_csrf_token)
    return login


# 只用於登出、修改密碼和查詢目前登入者，其他 API 使用 LoggedIn 或 require_permission
LoggedInBeforePasswordChange = Annotated[CurrentLogin, Depends(get_login_before_password_change)]


def get_login(login: LoggedInBeforePasswordChange) -> CurrentLogin:
    auth.ensure_password_changed(login)
    return login


LoggedIn = Annotated[CurrentLogin, Depends(get_login)]


def get_admin_login(login: LoggedIn) -> CurrentLogin:
    auth.ensure_admin(login)
    return login


AdminLogin = Annotated[CurrentLogin, Depends(get_admin_login)]


def require_permission(permission: str) -> Callable[[CurrentLogin], CurrentLogin]:
    def check_permission(login: LoggedIn) -> CurrentLogin:
        auth.ensure_permission(login, permission)
        return login

    return check_permission
