from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import get_db
from app.main import app


def test_health_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_database_failure_without_details(client: TestClient) -> None:
    def unreachable_db() -> Iterator[Session]:
        engine = create_engine("postgresql+psycopg://someone:hidden-value@localhost:1/nowhere")
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = unreachable_db

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error"}
