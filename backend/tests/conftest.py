import os
import secrets
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/shipdash_test"
)

# 測試會改動資料，只允許連到名稱以 _test 結尾的資料庫，避免誤用開發或正式資料庫
if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    pytest.exit("TEST_DATABASE_URL 的資料庫名稱必須以 _test 結尾", returncode=1)

# 必須在匯入 app 之前設定，環境變數優先於 .env
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import AuditLog, User, UserSession  # noqa: E402

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(ALEMBIC_INI)


@pytest.fixture(scope="session")
def migrated_database(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")


@pytest.fixture
def db(migrated_database: None) -> Iterator[Session]:
    with get_engine().connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture(scope="session")
def delete_committed_users(migrated_database: None) -> Callable[[list[int]], None]:
    """刪除真的寫入資料庫的測試帳號。操作紀錄不能刪除，須暫時解除限制。"""

    def delete_users(user_ids: list[int]) -> None:
        with Session(get_engine()) as session:
            session.execute(text("ALTER TABLE audit_logs DISABLE TRIGGER audit_logs_append_only"))
            session.execute(delete(AuditLog))
            session.execute(text("ALTER TABLE audit_logs ENABLE TRIGGER audit_logs_append_only"))
            session.execute(delete(UserSession).where(UserSession.user_id.in_(user_ids)))
            session.execute(delete(User).where(User.id.in_(user_ids)))
            session.commit()

    return delete_users
