"""Pytest fixtures for isolated database and FastAPI TestClient."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.database.base import Base
from app.database.session import build_engine
from app.dependencies import get_db
from app.main import create_app


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session]:
    """Create a fresh SQLite database and SQLAlchemy session for each test."""
    db_path = tmp_path / "test_sentinel.db"
    engine = build_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    session = testing_session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient]:
    """Provide a FastAPI TestClient wired to the isolated test database."""
    monkeypatch.setenv("ENABLE_SCHEDULER", "false")
    from app.config import get_settings

    get_settings.cache_clear()
    app = create_app()

    def _override_get_db() -> Generator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


@pytest.fixture()
def mock_public_dns(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub DNS resolution in security module to return a deterministic public IP."""
    monkeypatch.setattr(
        "app.core.security.resolve_and_validate_host",
        lambda _host, _port: ["93.184.216.34"],
    )
