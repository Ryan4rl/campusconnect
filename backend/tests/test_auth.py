"""Authentication flow tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    RecordingEmailSender,
    auth_headers,
    login,
    register,
    register_and_login,
    unique_email,
)


def test_register_creates_unverified_account(client: TestClient, sender: RecordingEmailSender) -> None:
    email = unique_email()
    response = register(client, email=email)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == email
    assert body["is_email_verified"] is False
    assert "password" not in body
    assert len(sender.messages) == 1
    assert sender.last_message().to == email


def test_register_normalizes_email_and_rejects_duplicates(client: TestClient) -> None:
    email = unique_email()
    assert register(client, email=email.upper()).status_code == 201

    duplicate = register(client, email=email)
    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]


def test_register_rejects_invalid_payload(client: TestClient) -> None:
    assert register(client, email="not-an-email").status_code == 422
    assert register(client, email=unique_email(), password="short").status_code == 422
    assert register(client, email=unique_email(), full_name="   ").status_code == 422


def test_login_rejects_bad_credentials_without_leaking_account_state(client: TestClient) -> None:
    email = unique_email()
    register(client, email=email)

    wrong_password = login(client, email=email, password="WrongPass123!")
    unknown_account = login(client, email=unique_email(), password="WrongPass123!")

    assert wrong_password.status_code == 401
    assert unknown_account.status_code == 401
    assert wrong_password.json() == unknown_account.json()


def test_login_returns_token_pair_and_me_endpoint_accepts_it(client: TestClient) -> None:
    email = unique_email()
    tokens = register_and_login(client, email=email)

    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] > 0

    me = client.get("/api/v1/users/me", headers=auth_headers(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == email
    assert me.json()["full_name"] == "Ada Lovelace"


def test_me_requires_a_valid_token(client: TestClient) -> None:
    anonymous = client.get("/api/v1/users/me")
    assert anonymous.status_code == 401
    assert anonymous.headers["www-authenticate"] == "Bearer"

    garbage = client.get("/api/v1/users/me", headers=auth_headers("not-a-jwt"))
    assert garbage.status_code == 401


def test_email_verification_is_single_use(client: TestClient, sender: RecordingEmailSender) -> None:
    tokens = register_and_login(client, email=unique_email())
    token = sender.last_token()

    verified = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verified.status_code == 200

    me = client.get("/api/v1/users/me", headers=auth_headers(tokens["access_token"]))
    assert me.json()["is_email_verified"] is True

    reused = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert reused.status_code == 400


def test_verify_email_rejects_unknown_token(client: TestClient) -> None:
    response = client.post("/api/v1/auth/verify-email", json={"token": "nope"})
    assert response.status_code == 400


def test_refresh_rotates_and_reuse_ends_every_session(client: TestClient) -> None:
    first = register_and_login(client, email=unique_email())

    second = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert second.status_code == 200
    second_tokens = second.json()
    assert second_tokens["refresh_token"] != first["refresh_token"]

    # New access token works.
    assert client.get(
        "/api/v1/users/me", headers=auth_headers(second_tokens["access_token"])
    ).status_code == 200

    # Replaying the consumed token is treated as theft.
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert replay.status_code == 401

    # ...which invalidates the rotated token too.
    after_replay = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": second_tokens["refresh_token"]}
    )
    assert after_replay.status_code == 401


def test_logout_revokes_refresh_token(client: TestClient) -> None:
    tokens = register_and_login(client, email=unique_email())

    logout = client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    assert logout.status_code == 204

    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    ).status_code == 401


def test_password_reset_end_to_end(client: TestClient, sender: RecordingEmailSender) -> None:
    email = unique_email()
    before_reset = register_and_login(client, email=email)

    requested = client.post("/api/v1/auth/password/reset-request", json={"email": email})
    assert requested.status_code == 202

    reset_token = sender.last_token()
    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": reset_token, "new_password": "BrandNewPass456!"},
    )
    assert reset.status_code == 200

    # Old credentials are rejected, new ones work.
    assert login(client, email=email).status_code == 401
    assert login(client, email=email, password="BrandNewPass456!").status_code == 200

    # Existing sessions were revoked by the password change.
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": before_reset["refresh_token"]}
    ).status_code == 401

    # The reset token cannot be reused.
    assert client.post(
        "/api/v1/auth/password/reset",
        json={"token": reset_token, "new_password": "AnotherPass789!"},
    ).status_code == 400


def test_password_reset_does_not_disclose_missing_accounts(
    client: TestClient, sender: RecordingEmailSender
) -> None:
    response = client.post(
        "/api/v1/auth/password/reset-request", json={"email": unique_email()}
    )
    assert response.status_code == 202
    assert sender.messages == []
