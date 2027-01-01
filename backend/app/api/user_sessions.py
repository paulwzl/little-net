from fastapi import APIRouter, status

from app.api.dependencies import AdminLogin, DbSession
from app.schemas.common import PageNumber, PageSize, RecordId
from app.schemas.errors import ErrorOut
from app.schemas.user_sessions import UserSessionListOut, UserSessionOut
from app.services import user_sessions

router = APIRouter(
    prefix="/user-sessions",
    tags=["登入中的裝置"],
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


@router.get("", summary="所有使用者登入中的裝置")
def list_sessions(
    login: AdminLogin, db: DbSession, page: PageNumber = 1, page_size: PageSize = 50
) -> UserSessionListOut:
    rows, total = user_sessions.list_active_sessions(db, page=page, page_size=page_size)
    return UserSessionListOut(
        items=[
            UserSessionOut(
                id=session.id,
                user_id=user.id,
                username=user.username,
                display_name=user.display_name,
                device_label=session.device_label,
                ip_address=session.ip_address,
                created_at=session.created_at,
                last_seen_at=session.last_seen_at,
                is_current=session.id == login.session.id,
            )
            for session, user in rows
        ],
        total=total,
    )


@router.delete("/{session_id}", summary="強制登出", status_code=status.HTTP_204_NO_CONTENT)
def end_session(session_id: RecordId, login: AdminLogin, db: DbSession) -> None:
    user_sessions.end_session(db, login, session_id)
