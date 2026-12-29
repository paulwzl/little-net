from datetime import timedelta

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SystemSetting

LOGIN_LIMITS_KEY = "login_session"


class LoginLimits(BaseModel):
    idle_hours: int = Field(default=8, ge=1, le=24)
    max_days: int = Field(default=7, ge=1, le=30)

    @property
    def idle_time(self) -> timedelta:
        return timedelta(hours=self.idle_hours)

    @property
    def max_time(self) -> timedelta:
        return timedelta(days=self.max_days)


def get_login_limits(db: Session) -> LoginLimits:
    value = db.scalar(select(SystemSetting.value).where(SystemSetting.key == LOGIN_LIMITS_KEY))
    return LoginLimits() if value is None else LoginLimits.model_validate(value)
