from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.errors import ErrorOut
from app.services.errors import (
    ConflictError,
    InvalidInputError,
    NotAuthenticatedError,
    NotFoundError,
    PermissionDeniedError,
    ServiceError,
    TooManyAttemptsError,
)

STATUS_CODES: dict[type[ServiceError], int] = {
    NotAuthenticatedError: status.HTTP_401_UNAUTHORIZED,
    PermissionDeniedError: status.HTTP_403_FORBIDDEN,
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    InvalidInputError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    TooManyAttemptsError: status.HTTP_429_TOO_MANY_REQUESTS,
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ServiceError)
    def handle_service_error(request: Request, error: ServiceError) -> JSONResponse:
        return _error_response(
            STATUS_CODES[type(error)],
            ErrorOut(code=error.code, message=error.message, field=error.field),
        )

    # FastAPI 預設會把使用者輸入的內容放進錯誤訊息，密碼會因此外洩
    @app.exception_handler(RequestValidationError)
    def handle_invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        location = error.errors()[0]["loc"]
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ErrorOut(
                code="invalid_input",
                message="資料格式錯誤或缺少必填欄位",
                field=str(location[-1]) if len(location) > 1 else None,
            ),
        )


def _error_response(status_code: int, error: ErrorOut) -> JSONResponse:
    return JSONResponse(error.model_dump(), status_code)
