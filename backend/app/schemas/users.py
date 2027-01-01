from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.schemas.text import reject_invisible_characters
from app.services.users import UserStatus

NewUsername = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9._-]{3,30}$")
]
DisplayName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
    AfterValidator(reject_invisible_characters),
]


class UserCreateIn(BaseModel):
    username: NewUsername = Field(description="3 到 30 個英文、數字或 . _ -，建立後不能修改")
    display_name: DisplayName


class UserUpdateIn(BaseModel):
    display_name: DisplayName | None = None
    is_active: bool | None = None


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    role_name: str
    is_active: bool
    status: UserStatus
    last_login_at: datetime | None


class UserListOut(BaseModel):
    items: list[UserOut]
    total: int


class TemporaryPasswordOut(BaseModel):
    user: UserOut
    temporary_password: str = Field(description="只在這次回傳，之後無法再查詢")
