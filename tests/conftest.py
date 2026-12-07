from collections.abc import Callable
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def test_database():
    original_database_url = os.environ.get("DATABASE_URL")
    with TemporaryDirectory(prefix="todo-list-api-tests-") as directory:
        database_path = Path(directory, "test.db").as_posix()
        os.environ["DATABASE_URL"] = f"sqlite:///{database_path}"
        yield
        from app.database import engine

        engine.dispose()
    if original_database_url is None:
        os.environ.pop("DATABASE_URL", None)
    else:
        os.environ["DATABASE_URL"] = original_database_url


@pytest.fixture
def testclient(test_database):
    from app.main import app

    client_ip = f"198.51.{uuid4().bytes[0]}.{uuid4().bytes[1]}"
    with TestClient(app, client=(client_ip, 50000)) as client:
        yield client


@pytest.fixture
def register_user(testclient) -> Callable[..., object]:
    def register(
        name: str = "Test User",
        email: str | None = None,
        password: str = "Strong-password-123",
    ):
        return testclient.post(
            "/register",
            json={
                "name": name,
                "email": email or f"{uuid4().hex}@example.com",
                "password": password,
            },
        )

    return register


@pytest.fixture
def authenticated_headers(register_user):
    def headers():
        response = register_user()
        assert response.status_code == 201
        token = response.json()["token"]
        return {"Authorization": f"Bearer {token}"}

    return headers
