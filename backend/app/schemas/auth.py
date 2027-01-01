from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, SecretStr

from app.schemas.text import reject_null_character


def _reject_incomplete_character(value: SecretStr) -> SecretStr:
    # JSON 可以送出不完整的 Unicode 字元，這種字元無法計算密碼的雜湊值
    if any("\ud800" <= character <= "\udfff" for character in value.get_secret_value()):
        raise ValueError("不可包含不完整的字元")
    return value


Username = Annotated[
    str, Field(min_length=1, max_length=100), AfterValidator(reject_null_character)
]
Password = Annotated[
    SecretStr,
    Field(min_length=1, max_length=1024),
    AfterValidator(_reject_incomplete_character),
]


class LoginIn(BaseModel):
    username: Username
    password: Password


class ChangePasswordIn(BaseModel):
    current_password: Password
    new_password: Password


class CurrentUserOut(BaseModel):
    id: int
    username: str
    display_name: str
    role_code: str
    role_name: str
    permissions: list[str]
    must_change_password: bool
    csrf_token: str
