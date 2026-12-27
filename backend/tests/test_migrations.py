from pathlib import Path

from alembic import command
from alembic.config import Config

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def test_migrations_apply_and_match_models() -> None:
    config = Config(ALEMBIC_INI)

    command.upgrade(config, "head")
    # 資料表定義有修改，但沒有建立對應的 migration 時會失敗
    command.check(config)
