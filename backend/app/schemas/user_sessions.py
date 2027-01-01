from datetime import datetime

from pydantic import BaseModel


class UserSessionOut(BaseModel):
    id: int
    user_id: int
    username: str
    display_name: str
    device_label: str | None
    ip_address: str | None
    created_at: datetime
    last_seen_at: datetime
    is_current: bool


class UserSessionListOut(BaseModel):
    items: list[UserSessionOut]
    total: int
