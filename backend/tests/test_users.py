"""Profile endpoint tests."""

import uuid

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, register_and_login, unique_email


def test_public_profile_hides_private_fields(client: TestClient) -> None:
    tokens = register_and_login(client, email=unique_email())

    me = client.get("/api/v1/users/me", headers=auth_headers(tokens["access_token"])).json()
    public = client.get(f"/api/v1/users/{me['id']}")

    assert public.status_code == 200
    body = public.json()
    assert body["full_name"] == me["full_name"]
    assert "email" not in body
    assert "is_email_verified" not in body


def test_patch_me_updates_display_name(client: TestClient) -> None:
    tokens = register_and_login(client, email=unique_email())
    headers = auth_headers(tokens["access_token"])

    response = client.patch("/api/v1/users/me", json={"full_name": "  Grace Hopper  "}, headers=headers)

    assert response.status_code == 200
    assert response.json()["full_name"] == "Grace Hopper"
    assert client.get("/api/v1/users/me", headers=headers).json()["full_name"] == "Grace Hopper"


def test_patch_me_requires_authentication(client: TestClient) -> None:
    response = client.patch("/api/v1/users/me", json={"full_name": "Nobody"})
    assert response.status_code == 401


def test_patch_me_rejects_blank_name(client: TestClient) -> None:
    tokens = register_and_login(client, email=unique_email())
    response = client.patch(
        "/api/v1/users/me",
        json={"full_name": "   "},
        headers=auth_headers(tokens["access_token"]),
    )
    assert response.status_code == 422


def test_unknown_profile_returns_404(client: TestClient) -> None:
    assert client.get(f"/api/v1/users/{uuid.uuid4()}").status_code == 404
