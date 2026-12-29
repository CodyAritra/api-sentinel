"""FastAPI dependency providers."""

from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database.session import get_db_session


def get_db() -> Generator[Session]:
    """Provide a SQLAlchemy Session per request."""
    yield from get_db_session()
