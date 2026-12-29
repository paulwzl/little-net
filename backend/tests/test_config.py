import secrets

import pytest
from pydantic import ValidationError

from app.config import Settings


@pytest.mark.parametrize(
    "url",
    ["postgresql://u:p@localhost:5432/db", "postgresql+psycopg://u:p@localhost:5432/db"],
)
def test_database_url_uses_psycopg3(url: str) -> None:
    assert Settings(database_url=url).database_url == "postgresql+psycopg://u:p@localhost:5432/db"


def test_short_secret_key_is_rejected_without_showing_values() -> None:
    short_key = secrets.token_hex(8)

    with pytest.raises(ValidationError) as error:
        Settings.model_validate(
            {"database_url": "postgresql://u:hidden-value@localhost/db", "secret_key": short_key}
        )

    assert short_key not in str(error.value)
    assert "hidden-value" not in str(error.value)
