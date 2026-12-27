import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_db

logger = logging.getLogger(__name__)
router = APIRouter(tags=["系統"])


class HealthOut(BaseModel):
    status: Literal["ok", "error"]


@router.get("/health", summary="系統狀態", responses={503: {"model": HealthOut}})
def health(response: Response, db: Annotated[Session, Depends(get_db)]) -> HealthOut:
    """確認後端與資料庫可用。不需登入，因此不回傳版本、連線位址或錯誤細節。"""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("資料庫連線失敗")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthOut(status="error")
    return HealthOut(status="ok")
