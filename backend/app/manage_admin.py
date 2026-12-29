import argparse
import sys
from collections.abc import Sequence
from getpass import getpass

from sqlalchemy.orm import Session

from app.db import get_engine
from app.services.admin_accounts import create_first_admin, reset_admin_password
from app.services.errors import InvalidInputError, ServiceError

ACTIONS = {"create": create_first_admin, "reset": reset_admin_password}


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.manage_admin", description="建立系統管理員，或重設系統管理員的密碼"
    )
    parser.add_argument("action", choices=ACTIONS, help="create：建立，reset：重設密碼")
    parser.add_argument("--username", default="admin", help="帳號，預設為 admin")
    options = parser.parse_args(arguments)

    try:
        password = _read_new_password()
        with Session(get_engine()) as db:
            ACTIONS[options.action](db, options.username, password)
    except ServiceError as error:
        sys.stderr.write(f"{error.message}\n")
        return 1

    sys.stdout.write("完成，請使用新密碼登入。\n")
    return 0


def _read_new_password() -> str:
    password = getpass("新密碼（輸入時不顯示）：")
    if getpass("再輸入一次：") != password:
        raise InvalidInputError("password_mismatch", "兩次輸入的密碼不同，請重新執行")
    return password


if __name__ == "__main__":
    sys.exit(main())
