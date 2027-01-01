from typing import Annotated

from fastapi import APIRouter, Query, status
from pydantic import AfterValidator

from app.api.dependencies import AdminLogin, DbSession
from app.schemas.common import PageNumber, PageSize, RecordId
from app.schemas.errors import ErrorOut
from app.schemas.text import reject_null_character
from app.schemas.users import (
    TemporaryPasswordOut,
    UserCreateIn,
    UserListOut,
    UserOut,
    UserUpdateIn,
)
from app.services import users
from app.services.users import NewTemporaryPassword, UserDetail

router = APIRouter(
    prefix="/users",
    tags=["使用者"],
    responses={
        code: {"model": ErrorOut}
        for code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_404_NOT_FOUND,
            status.HTTP_409_CONFLICT,
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    },
)


@router.get("", summary="使用者清單")
def list_users(
    login: AdminLogin,
    db: DbSession,
    search: Annotated[
        str,
        Query(max_length=100, description="姓名或帳號的一部分"),
        AfterValidator(reject_null_character),
    ] = "",
    is_active: bool | None = None,
    page: PageNumber = 1,
    page_size: PageSize = 50,
) -> UserListOut:
    details, total = users.list_users(
        db, search=search.strip(), is_active=is_active, page=page, page_size=page_size
    )
    return UserListOut(items=[_user(detail) for detail in details], total=total)


@router.post("", summary="新增使用者", status_code=status.HTTP_201_CREATED)
def create_user(new_user: UserCreateIn, login: AdminLogin, db: DbSession) -> TemporaryPasswordOut:
    """目前只能新增系統管理員。臨時密碼 7 天內有效，第一次登入必須修改。"""
    return _temporary_password(
        users.create_user(db, login, new_user.username, new_user.display_name)
    )


@router.patch("/{user_id}", summary="修改姓名、停用或重新啟用")
def update_user(
    user_id: RecordId, changes: UserUpdateIn, login: AdminLogin, db: DbSession
) -> UserOut:
    """停用後，所有裝置的登入立即失效。"""
    return _user(
        users.update_user(
            db,
            login,
            user_id,
            display_name=changes.display_name,
            is_active=changes.is_active,
        )
    )


@router.post("/{user_id}/reset-password", summary="重設密碼")
def reset_password(user_id: RecordId, login: AdminLogin, db: DbSession) -> TemporaryPasswordOut:
    """產生新的臨時密碼並解除鎖定，所有裝置的登入立即失效。"""
    return _temporary_password(users.reset_password(db, login, user_id))


@router.post("/{user_id}/unlock", summary="解除登入鎖定", status_code=status.HTTP_204_NO_CONTENT)
def unlock_user(user_id: RecordId, login: AdminLogin, db: DbSession) -> None:
    users.unlock_user(db, login, user_id)


def _user(detail: UserDetail) -> UserOut:
    return UserOut(
        id=detail.user.id,
        username=detail.user.username,
        display_name=detail.user.display_name,
        role_name=detail.role_name,
        is_active=detail.user.is_active,
        status=detail.status,
        last_login_at=detail.user.last_login_at,
    )


def _temporary_password(new_password: NewTemporaryPassword) -> TemporaryPasswordOut:
    return TemporaryPasswordOut(
        user=_user(new_password.detail), temporary_password=new_password.password
    )
