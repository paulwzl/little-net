import secrets
from functools import lru_cache
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.services.errors import InvalidInputError

PASSWORD_MIN_LENGTH = 15
PASSWORD_MAX_LENGTH = 128
TEMPORARY_PASSWORD_GROUPS = 4
TEMPORARY_PASSWORD_GROUP_LENGTH = 4
# 用於臨時密碼，不含容易看錯的字：0、o、1、i、l
EASY_TO_READ_CHARACTERS = "abcdefghjkmnpqrstuvwxyz23456789"
COMMON_PASSWORDS_FILE = Path(__file__).with_name("common_passwords.txt")

# OWASP 建議的最低參數。每次登入使用 19 MiB 記憶體，提高前須考量同時登入的人數
_hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def generate_temporary_password() -> str:
    return "-".join(
        "".join(
            secrets.choice(EASY_TO_READ_CHARACTERS) for _ in range(TEMPORARY_PASSWORD_GROUP_LENGTH)
        )
        for _ in range(TEMPORARY_PASSWORD_GROUPS)
    )


def password_matches(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


@lru_cache
def unknown_user_hash() -> str:
    return hash_password("")


@lru_cache
def _common_passwords() -> frozenset[str]:
    return frozenset(COMMON_PASSWORDS_FILE.read_text(encoding="utf-8").split())


def _is_repeated(password: str) -> bool:
    return any(
        all(character == password[index % size] for index, character in enumerate(password))
        for size in range(1, len(password) // 2 + 1)
    )


def ensure_acceptable_password(password: str, username: str, field: str) -> None:
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        raise InvalidInputError(
            "password_length_invalid",
            f"密碼長度須為 {PASSWORD_MIN_LENGTH} 到 {PASSWORD_MAX_LENGTH} 個字",
            field,
        )
    normalized = password.lower()
    if username.lower() in normalized:
        raise InvalidInputError("password_contains_username", "密碼不可包含帳號", field)
    if normalized in _common_passwords() or _is_repeated(normalized):
        raise InvalidInputError(
            "password_too_common", "這個密碼太容易被猜到，請改用其他密碼", field
        )
