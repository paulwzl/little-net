import argparse
import sys
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.db import get_engine
from app.services.admin_accounts import create_first_admin, reset_admin_password
from app.services.errors import ServiceError

ACTIONS = {"create": create_first_admin, "reset": reset_admin_password}


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.manage_admin", description="建立系統管理員，或重設系統管理員的密碼"
    )
    parser.add_argument("action", choices=ACTIONS, help="create：建立，reset：重設密碼")
    parser.add_argument("--username", default="admin", help="帳號，預設為 admin")
    options = parser.parse_args(arguments)

    with Session(get_engine()) as db:
        try:
            one_time_password = ACTIONS[options.action](db, options.username)
        except ServiceError as error:
            sys.stderr.write(f"{error.message}\n")
            return 1

    sys.stdout.write(
        f"帳號：{options.username.strip()}\n"
        f"一次性密碼：{one_time_password}\n"
        "密碼只顯示這一次，首次登入須修改。\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
