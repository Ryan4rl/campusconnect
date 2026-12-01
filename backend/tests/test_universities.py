"""University tenant and campus endpoint tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers,
    create_university,
    register_and_login,
    unique_email,
)


def test_list_universities_is_public_and_paginated(client: TestClient) -> None:
    first = register_and_login(client, email=unique_email())
    create_university(client, first["access_token"], name="Alpha University", slug="alpha")
    create_university(client, first["access_token"], name="Beta University", slug="beta")

    all_items = client.get("/api/v1/universities")
    assert all_items.status_code == 200
    assert all_items.json()["total"] == 2
    assert [item["slug"] for item in all_items.json()["items"]] == ["alpha", "beta"]

    page = client.get("/api/v1/universities?limit=1&offset=1")
    assert page.json()["total"] == 2
    assert [item["slug"] for item in page.json()["items"]] == ["beta"]

    assert client.get("/api/v1/universities?limit=0").status_code == 422


def test_creating_university_grants_admin_membership(client: TestClient) -> None:
    tokens = register_and_login(client, email=unique_email())
    university = create_university(client, tokens["access_token"], slug="campus-one")

    memberships = client.get(
        "/api/v1/users/me/memberships", headers=auth_headers(tokens["access_token"])
    )
    assert memberships.status_code == 200
    body = memberships.json()
    assert len(body) == 1
    assert body[0]["role"] == "university_admin"
    assert body[0]["student_verified"] is True
    assert body[0]["university"]["slug"] == university["slug"]
    assert body[0]["university"]["id"] == university["id"]


def test_university_slug_is_unique_and_validated(client: TestClient) -> None:
    tokens = register_and_login(client, email=unique_email())
    create_university(client, tokens["access_token"], slug="example-uni")

    duplicate = client.post(
        "/api/v1/universities",
        json={"name": "Other University", "slug": "example-uni"},
        headers=auth_headers(tokens["access_token"]),
    )
    assert duplicate.status_code == 409

    invalid = client.post(
        "/api/v1/universities",
        json={"name": "Invalid", "slug": "Not A Slug"},
        headers=auth_headers(tokens["access_token"]),
    )
    assert invalid.status_code == 422

    assert client.get("/api/v1/universities/missing").status_code == 404


def test_unauthenticated_user_cannot_create_university(client: TestClient) -> None:
    response = client.post("/api/v1/universities", json={"name": "No Auth University"})
    assert response.status_code == 401


def test_campus_creation_is_admin_only(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    university = create_university(client, founder["access_token"], slug="campus-test")

    denied = client.post(
        f"/api/v1/universities/{university['slug']}/campuses",
        json={"name": "Main Campus", "city": "Lagos"},
        headers=auth_headers(student["access_token"]),
    )
    assert denied.status_code == 403

    created = client.post(
        f"/api/v1/universities/{university['slug']}/campuses",
        json={"name": "Main Campus", "city": "Lagos"},
        headers=auth_headers(founder["access_token"]),
    )
    assert created.status_code == 201
    assert created.json()["city"] == "Lagos"
    assert created.json()["university_id"] == university["id"]

    duplicate = client.post(
        f"/api/v1/universities/{university['slug']}/campuses",
        json={"name": "Main Campus"},
        headers=auth_headers(founder["access_token"]),
    )
    assert duplicate.status_code == 409

    listed = client.get(f"/api/v1/universities/{university['slug']}/campuses")
    assert [item["name"] for item in listed.json()] == ["Main Campus"]
