"""Shared pytest fixtures: isolated database, API client, captured emails."""

import os
import re
import uuid
from collections.abc import Iterator
from typing import Any

# Settings are cached at import time, so test configuration must be in place
# before the application modules are imported.
os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789abcdef0123456789abcdef")
os.environ.setdefault("ENVIRONMENT", "local")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from app.services.email import EmailMessage, get_email_sender  # noqa: E402

TOKEN_PATTERN = re.compile(r"token=([A-Za-z0-9_\-]+)")


class RecordingEmailSender:
    """Captures outbound emails instead of logging them."""

    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []

    def send(self, message: EmailMessage) -> None:
        self.messages.append(message)

    def last_message(self) -> EmailMessage:
        assert self.messages, "no email was sent"
        return self.messages[-1]

    def last_token(self) -> str:
        match = TOKEN_PATTERN.search(self.last_message().text)
        assert match is not None, "email contains no token"
        return match.group(1)


@pytest.fixture
def db_session() -> Iterator[Session]:
    """A throwaway SQLite database per test (no PostgreSQL required)."""
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def sender() -> RecordingEmailSender:
    return RecordingEmailSender()


@pytest.fixture
def client(db_session: Session, sender: RecordingEmailSender) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_email_sender] = lambda: sender
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register(
    client: TestClient,
    *,
    email: str = "student@example.edu",
    full_name: str = "Ada Lovelace",
    password: str = "S3curePass!",
) -> Any:
    """Helper: register a user and return the response."""
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )


def login(client: TestClient, *, email: str = "student@example.edu", password: str = "S3curePass!") -> Any:
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_and_login(
    client: TestClient,
    *,
    email: str = "student@example.edu",
    full_name: str = "Ada Lovelace",
    password: str = "S3curePass!",
) -> dict[str, Any]:
    """Register a user, sign in and return the token pair payload."""
    created = register(client, email=email, full_name=full_name, password=password)
    assert created.status_code == 201, created.text
    response = login(client, email=email, password=password)
    assert response.status_code == 200, response.text
    return dict(response.json())


def unique_email() -> str:
    return f"user-{uuid.uuid4().hex[:8]}@example.edu"


def create_university(
    client: TestClient,
    token: str,
    *,
    name: str = "Example University",
    slug: str | None = None,
    email_domain: str | None = None,
) -> dict[str, Any]:
    """Helper: create a university as an authenticated founder."""
    payload: dict[str, Any] = {"name": name}
    if slug is not None:
        payload["slug"] = slug
    if email_domain is not None:
        payload["email_domain"] = email_domain

    response = client.post(
        "/api/v1/universities", json=payload, headers=auth_headers(token)
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def apply_to_join(
    client: TestClient,
    token: str,
    slug: str,
    *,
    student_email: str | None = None,
    message: str | None = None,
) -> Any:
    payload: dict[str, Any] = {}
    if student_email is not None:
        payload["student_email"] = student_email
    if message is not None:
        payload["message"] = message
    return client.post(
        f"/api/v1/universities/{slug}/join-requests",
        json=payload,
        headers=auth_headers(token),
    )


def create_faculty(
    client: TestClient,
    token: str,
    slug: str,
    *,
    name: str = "Computer Science",
    code: str = "CS",
) -> dict[str, Any]:
    response = client.post(
        f"/api/v1/universities/{slug}/faculties",
        json={"name": name, "code": code},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def create_course(
    client: TestClient,
    token: str,
    slug: str,
    faculty_id: str,
    *,
    code: str = "CS101",
    title: str = "Introduction to Computing",
) -> dict[str, Any]:
    response = client.post(
        f"/api/v1/universities/{slug}/courses",
        json={"faculty_id": faculty_id, "code": code, "title": title, "credits": 3},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def create_subject(
    client: TestClient,
    token: str,
    course_id: str,
    *,
    name: str = "Data Structures",
    code: str = "CS201",
) -> dict[str, Any]:
    response = client.post(
        f"/api/v1/courses/{course_id}/subjects",
        json={"name": name, "code": code},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())
