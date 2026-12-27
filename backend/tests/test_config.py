import pytest

from app.config import Settings


@pytest.mark.parametrize(
    "url",
    ["postgresql://u:p@localhost:5432/db", "postgresql+psycopg://u:p@localhost:5432/db"],
)
def test_database_url_uses_psycopg3(url: str) -> None:
    assert Settings(database_url=url).database_url == "postgresql+psycopg://u:p@localhost:5432/db"
