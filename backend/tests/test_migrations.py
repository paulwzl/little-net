from alembic import command
from alembic.config import Config


def test_migrations_apply_and_match_models(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")
    # 資料表定義有修改，但沒有建立對應的 migration 時會失敗
    command.check(alembic_config)


def test_migrations_can_be_reverted(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")

    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")

    command.check(alembic_config)
