"""Student service categories, listings and contact request tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers,
    create_university,
    join_university,
    register_and_login,
    unique_email,
)


def _create_category(client: TestClient, token: str, slug: str, **overrides: object) -> dict:
    payload = {"name": "Tutoring", "description": "One-on-one help"}
    payload.update(overrides)
    response = client.post(
        f"/api/v1/service-categories?university={slug}",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def _create_listing(client: TestClient, token: str, slug: str, category_id: str, **overrides: object) -> dict:
    payload = {
        "category_id": category_id,
        "title": "Maths tutoring",
        "description": "Calculus and algebra, evenings",
        "price_text": "500 per hour",
        "location": "Library",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/services?university={slug}",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def test_categories_are_admin_only_and_listings_need_membership(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    member = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="svc-basic")
    join_university(client, founder["access_token"], member["access_token"], "svc-basic")

    denied = client.post(
        "/api/v1/service-categories?university=svc-basic",
        json={"name": "Design"},
        headers=auth_headers(member["access_token"]),
    )
    assert denied.status_code == 403

    category = _create_category(client, founder["access_token"], "svc-basic")
    assert category["slug"] == "tutoring"
    assert category["is_active"] is True
    duplicate = client.post(
        "/api/v1/service-categories?university=svc-basic",
        json={"name": "Tutoring"},
        headers=auth_headers(founder["access_token"]),
    )
    assert duplicate.status_code == 409

    listed = client.get("/api/v1/service-categories?university=svc-basic")
    assert listed.status_code == 200
    assert [c["name"] for c in listed.json()] == ["Tutoring"]
    assert client.get("/api/v1/service-categories").status_code == 422

    no_tenant = client.post(
        "/api/v1/services",
        json={"category_id": category["id"], "title": "X help", "description": "Desc"},
        headers=auth_headers(member["access_token"]),
    )
    assert no_tenant.status_code == 422
    denied_listing = client.post(
        "/api/v1/services?university=svc-basic",
        json={"category_id": category["id"], "title": "X help", "description": "Desc"},
        headers=auth_headers(outsider["access_token"]),
    )
    assert denied_listing.status_code == 403

    listing = _create_listing(client, member["access_token"], "svc-basic", category["id"])
    assert listing["status"] == "active"
    assert listing["category"]["slug"] == "tutoring"
    assert listing["provider"]["full_name"] == "Ada Lovelace"
    assert "email" not in listing["provider"]
    assert listing["request_count"] == 0

    assert client.get("/api/v1/services?university=svc-basic").json()["total"] == 1
    assert client.get(f"/api/v1/services?university=svc-basic&category_id={category['id']}").json()["total"] == 1
    assert client.get("/api/v1/services?university=svc-basic&q=maths").json()["total"] == 1
    assert client.get("/api/v1/services?university=svc-basic&q=zzz").json()["total"] == 0
    assert client.get(f"/api/v1/services/{listing['id']}").json()["id"] == listing["id"]
    assert client.get("/api/v1/services/00000000-0000-0000-0000-000000000000").status_code == 404

    mine = client.get("/api/v1/users/me/services", headers=auth_headers(member["access_token"]))
    assert mine.json()["total"] == 1
    assert mine.json()["items"][0]["id"] == listing["id"]
    assert client.get("/api/v1/users/me/services").status_code == 401


def test_listing_edits_are_provider_scoped_and_category_is_tenant_checked(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    provider = register_and_login(client, email=unique_email())
    other = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="svc-edit")
    create_university(client, founder["access_token"], name="Other Uni", slug="svc-other")
    join_university(client, founder["access_token"], provider["access_token"], "svc-edit")
    join_university(client, founder["access_token"], other["access_token"], "svc-edit")
    category = _create_category(client, founder["access_token"], "svc-edit")
    foreign = _create_category(client, founder["access_token"], "svc-other", name="Printing")

    bad_category = client.post(
        "/api/v1/services?university=svc-edit",
        json={"category_id": foreign["id"], "title": "Help", "description": "Desc"},
        headers=auth_headers(provider["access_token"]),
    )
    assert bad_category.status_code == 404
    missing = client.post(
        "/api/v1/services?university=svc-edit",
        json={"category_id": "00000000-0000-0000-0000-000000000000", "title": "Help", "description": "Desc"},
        headers=auth_headers(provider["access_token"]),
    )
    assert missing.status_code == 404

    listing = _create_listing(client, provider["access_token"], "svc-edit", category["id"])
    denied = client.patch(
        f"/api/v1/services/{listing['id']}",
        json={"title": "Hijacked"},
        headers=auth_headers(other["access_token"]),
    )
    assert denied.status_code == 403
    patched = client.patch(
        f"/api/v1/services/{listing['id']}",
        json={"title": "Advanced maths tutoring", "status": "paused"},
        headers=auth_headers(provider["access_token"]),
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Advanced maths tutoring"
    assert patched.json()["status"] == "paused"
    assert client.get("/api/v1/services?university=svc-edit&status=paused").json()["total"] == 1
    assert client.get("/api/v1/services?university=svc-edit&status=active").json()["total"] == 0


def test_requests_flow_and_decisions(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    provider = register_and_login(client, email=unique_email())
    first = register_and_login(client, email=unique_email())
    second = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="svc-requests")
    for user in (provider, first, second):
        join_university(client, founder["access_token"], user["access_token"], "svc-requests")
    category = _create_category(client, founder["access_token"], "svc-requests")
    listing = _create_listing(client, provider["access_token"], "svc-requests", category["id"])
    url = f"/api/v1/services/{listing['id']}/requests"

    own = client.post(url, json={}, headers=auth_headers(provider["access_token"]))
    assert own.status_code == 403
    denied = client.post(url, json={}, headers=auth_headers(outsider["access_token"]))
    assert denied.status_code == 403

    first_req = client.post(url, json={"message": "Need help Friday"}, headers=auth_headers(first["access_token"]))
    assert first_req.status_code == 201
    assert first_req.json()["status"] == "pending"
    assert client.post(url, json={}, headers=auth_headers(first["access_token"])).status_code == 409
    second_req = client.post(url, json={}, headers=auth_headers(second["access_token"]))
    assert second_req.status_code == 201

    assert client.get(url, headers=auth_headers(first["access_token"])).status_code == 403
    requests = client.get(url, headers=auth_headers(provider["access_token"])).json()
    assert len(requests) == 2

    bad = client.put(f"{url}/{first_req.json()['id']}", json={"accept": True}, headers=auth_headers(first["access_token"]))
    assert bad.status_code == 403
    accepted = client.put(f"{url}/{first_req.json()['id']}", json={"accept": True}, headers=auth_headers(provider["access_token"]))
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    assert accepted.json()["reviewed_at"] is not None
    rejected = client.put(f"{url}/{second_req.json()['id']}", json={"accept": False}, headers=auth_headers(provider["access_token"]))
    assert rejected.json()["status"] == "rejected"
    assert client.put(f"{url}/{first_req.json()['id']}", json={"accept": False}, headers=auth_headers(provider["access_token"])).status_code == 409

    detail = client.get(f"/api/v1/services/{listing['id']}").json()
    assert detail["request_count"] == 2
    assert detail["status"] == "active"

    mine = client.get("/api/v1/users/me/service-requests", headers=auth_headers(first["access_token"]))
    assert mine.json()["total"] == 1
    assert mine.json()["items"][0]["status"] == "accepted"

    # A rejected requester may ask again; a pending duplicate may not.
    again = client.post(url, json={"message": "Trying again"}, headers=auth_headers(second["access_token"]))
    assert again.status_code == 201


def test_decide_requires_active_listing_and_no_rerequest_after_accept(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    provider = register_and_login(client, email=unique_email())
    customer = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="svc-decide")
    join_university(client, founder["access_token"], provider["access_token"], "svc-decide")
    join_university(client, founder["access_token"], customer["access_token"], "svc-decide")
    category = _create_category(client, founder["access_token"], "svc-decide")
    listing = _create_listing(client, provider["access_token"], "svc-decide", category["id"])
    url = f"/api/v1/services/{listing['id']}/requests"
    req = client.post(url, json={}, headers=auth_headers(customer["access_token"])).json()
    client.patch(f"/api/v1/services/{listing['id']}", json={"status": "closed"}, headers=auth_headers(provider["access_token"]))
    assert client.put(f"{url}/{req['id']}", json={"accept": True}, headers=auth_headers(provider["access_token"])).status_code == 409
    client.patch(f"/api/v1/services/{listing['id']}", json={"status": "active"}, headers=auth_headers(provider["access_token"]))
    assert client.put(f"{url}/{req['id']}", json={"accept": True}, headers=auth_headers(provider["access_token"])).status_code == 200
    assert client.post(url, json={}, headers=auth_headers(customer["access_token"])).status_code == 409


def test_paused_or_closed_listings_reject_requests(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    provider = register_and_login(client, email=unique_email())
    customer = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="svc-paused")
    join_university(client, founder["access_token"], provider["access_token"], "svc-paused")
    join_university(client, founder["access_token"], customer["access_token"], "svc-paused")
    category = _create_category(client, founder["access_token"], "svc-paused")
    listing = _create_listing(client, provider["access_token"], "svc-paused", category["id"])
    url = f"/api/v1/services/{listing['id']}/requests"

    for status_value in ("paused", "closed"):
        client.patch(
            f"/api/v1/services/{listing['id']}",
            json={"status": status_value},
            headers=auth_headers(provider["access_token"]),
        )
        assert client.post(url, json={}, headers=auth_headers(customer["access_token"])).status_code == 409

    client.patch(
        f"/api/v1/services/{listing['id']}",
        json={"status": "active"},
        headers=auth_headers(provider["access_token"]),
    )
    assert client.post(url, json={}, headers=auth_headers(customer["access_token"])).status_code == 201
