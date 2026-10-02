"""
Shared pytest fixtures.

Each test gets a fresh in-memory SQLite database with the app's get_db
dependency overridden to use it. SQLite stands in for Postgres here --
order_service._lock_products() skips row-locking on non-Postgres dialects
(SQLite doesn't support SELECT ... FOR UPDATE the same way), but the
transactional commit/rollback behavior these tests care about still runs
identically.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestingSessionLocal
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()


@pytest.fixture()
def client(db_session):
    return TestClient(app)


def register_and_login(client: TestClient, email: str, password: str, name: str, user_type: str) -> dict:
    client.post("/auth/register", json={"email": email, "password": password, "name": name, "user_type": user_type})
    resp = client.post(
    "/auth/login",
    data={
        "username": email,
        "password": password,
    },
)
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
