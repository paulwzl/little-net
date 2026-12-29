from fastapi import APIRouter, Request, Response, status

from app.api.dependencies import SESSION_COOKIE, DbSession, LoggedInBeforePasswordChange
from app.schemas.auth import ChangePasswordIn, CurrentUserOut, LoginIn
from app.schemas.errors import ErrorOut
from app.services import auth
from app.services.auth import CurrentLogin

router = APIRouter(
    prefix="/auth",
    tags=["登入與帳號"],
    responses={
        code: {"model": ErrorOut}
        for code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
    },
)


@router.post("/login", summary="登入")
def log_in(
    credentials: LoginIn, request: Request, response: Response, db: DbSession
) -> CurrentUserOut:
    new_login = auth.log_in(
        db,
        credentials.username.strip(),
        credentials.password.get_secret_value(),
        device_label=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    response.set_cookie(
        SESSION_COOKIE,
        new_login.token,
        max_age=int(new_login.max_time.total_seconds()),
        secure=True,
        httponly=True,
        samesite="lax",
    )
    return _current_user(new_login.current)


@router.post("/logout", summary="登出", status_code=status.HTTP_204_NO_CONTENT)
def log_out(login: LoggedInBeforePasswordChange, response: Response, db: DbSession) -> None:
    auth.log_out(db, login)
    response.delete_cookie(SESSION_COOKIE, secure=True, httponly=True, samesite="lax")


@router.get("/me", summary="目前登入者與權限")
def get_current_user(login: LoggedInBeforePasswordChange) -> CurrentUserOut:
    return _current_user(login)


@router.post("/change-password", summary="修改自己的密碼", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    passwords: ChangePasswordIn, login: LoggedInBeforePasswordChange, db: DbSession
) -> None:
    """修改後，其他裝置的登入立即失效。"""
    auth.change_password(
        db,
        login,
        passwords.current_password.get_secret_value(),
        passwords.new_password.get_secret_value(),
    )


def _current_user(login: CurrentLogin) -> CurrentUserOut:
    return CurrentUserOut(
        id=login.user.id,
        username=login.user.username,
        display_name=login.user.display_name,
        role_code=login.role.code,
        role_name=login.role.name,
        permissions=sorted(login.permissions),
        must_change_password=login.user.must_change_password,
        csrf_token=login.csrf_token,
    )
