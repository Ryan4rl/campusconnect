"""Lost-and-found reports, image links, claims and resolution tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers,
    create_faculty,
    create_university,
    join_university,
    register_and_login,
    unique_email,
)

OCCURRED = "2026-11-30T09:00:00+00:00"


def _setup_tenant(client: TestClient, token: str, slug: str) -> None:
    create_university(client, token, slug=slug)
    create_faculty(client, token, slug)


def _create_item(
    client: TestClient, token: str, slug: str, **overrides: object
) -> dict:
    payload = {
        "kind": "found",
        "title": "Blue backpack",
        "description": "Found near the library",
        "category": "bags",
        "location": "Library entrance",
        "occurred_at": OCCURRED,
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/lost-items?university={slug}",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def test_items_require_membership_and_support_filters(client: TestClient) -> None:
    reporter = register_and_login(client, email=unique_email())
    member = register_and_login(client, email=unique_email())
    other = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    _setup_tenant(client, reporter["access_token"], "lost-items")

    no_tenant = client.post(
        "/api/v1/lost-items",
        json={"kind": "lost", "title": "Keys", "category": "keys", "location": "Hall", "occurred_at": OCCURRED},
        headers=auth_headers(reporter["access_token"]),
    )
    assert no_tenant.status_code == 422

    denied = client.post(
        "/api/v1/lost-items?university=lost-items",
        json={"kind": "lost", "title": "Keys", "category": "keys", "location": "Hall", "occurred_at": OCCURRED},
        headers=auth_headers(outsider["access_token"]),
    )
    assert denied.status_code == 403

    join_university(client, reporter["access_token"], member["access_token"], "lost-items")
    join_university(client, reporter["access_token"], other["access_token"], "lost-items")
    item = _create_item(client, member["access_token"], "lost-items")
    assert item["status"] == "open"
    assert item["claim_count"] == 0
    assert item["images"] == []
    assert item["reporter"]["full_name"] == "Ada Lovelace"
    assert "email" not in item["reporter"]

    bad_kind = client.post(
        "/api/v1/lost-items?university=lost-items",
        json={"kind": "unknown", "title": "Keys", "category": "keys", "location": "Hall", "occurred_at": OCCURRED},
        headers=auth_headers(member["access_token"]),
    )
    assert bad_kind.status_code == 422

    naive = client.post(
        "/api/v1/lost-items?university=lost-items",
        json={"kind": "lost", "title": "Keys", "category": "keys", "location": "Hall", "occurred_at": "2026-11-30T09:00:00"},
        headers=auth_headers(member["access_token"]),
    )
    assert naive.status_code == 422

    _create_item(client, reporter["access_token"], "lost-items", kind="lost", title="Room key", category="keys")
    listed = client.get("/api/v1/lost-items?university=lost-items&kind=lost")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["title"] == "Room key"
    assert client.get("/api/v1/lost-items?university=lost-items&status=open").json()["total"] == 2
    assert client.get("/api/v1/lost-items?university=lost-items&category=bags").json()["total"] == 1
    assert client.get("/api/v1/lost-items?university=lost-items&q=backpack").json()["total"] == 1
    page = client.get("/api/v1/lost-items?university=lost-items&limit=1&offset=1")
    assert page.json()["total"] == 2
    assert len(page.json()["items"]) == 1

    assert client.get(f"/api/v1/lost-items/{item['id']}").json()["id"] == item["id"]
    assert client.get("/api/v1/lost-items/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.get("/api/v1/lost-items").status_code == 422

    denied_patch = client.patch(
        f"/api/v1/lost-items/{item['id']}",
        json={"title": "Hijacked"},
        headers=auth_headers(other["access_token"]),
    )
    assert denied_patch.status_code == 403

    patched = client.patch(
        f"/api/v1/lost-items/{item['id']}",
        json={"title": "Dark blue backpack"},
        headers=auth_headers(member["access_token"]),
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Dark blue backpack"

    forced_resolve = client.patch(
        f"/api/v1/lost-items/{item['id']}",
        json={"status": "resolved"},
        headers=auth_headers(member["access_token"]),
    )
    assert forced_resolve.status_code == 422


def test_image_links_are_metadata_only_and_author_scoped(client: TestClient) -> None:
    reporter = register_and_login(client, email=unique_email())
    other = register_and_login(client, email=unique_email())
    _setup_tenant(client, reporter["access_token"], "lost-images")
    item = _create_item(client, reporter["access_token"], "lost-images")
    url = f"/api/v1/lost-items/{item['id']}/images"

    denied = client.post(
        url,
        json={"url": "https://example.edu/photo.jpg"},
        headers=auth_headers(other["access_token"]),
    )
    assert denied.status_code == 403

    bad_url = client.post(
        url,
        json={"url": "ftp://example.edu/photo.jpg"},
        headers=auth_headers(reporter["access_token"]),
    )
    assert bad_url.status_code == 422

    created = client.post(
        url,
        json={"url": "https://example.edu/photo.jpg", "caption": "Front"},
        headers=auth_headers(reporter["access_token"]),
    )
    assert created.status_code == 201
    assert created.json()["position"] == 1
    assert created.json()["caption"] == "Front"

    for index in range(2, 6):
        added = client.post(
            url,
            json={"url": f"https://example.edu/photo{index}.jpg"},
            headers=auth_headers(reporter["access_token"]),
        )
        assert added.status_code == 201
        assert added.json()["position"] == index

    full = client.post(
        url,
        json={"url": "https://example.edu/six.jpg"},
        headers=auth_headers(reporter["access_token"]),
    )
    assert full.status_code == 409

    detail = client.get(f"/api/v1/lost-items/{item['id']}").json()
    assert [image["position"] for image in detail["images"]] == [1, 2, 3, 4, 5]

    removed = client.delete(
        f"{url}/{created.json()['id']}",
        headers=auth_headers(reporter["access_token"]),
    )
    assert removed.status_code == 204
    assert len(client.get(f"/api/v1/lost-items/{item['id']}").json()["images"]) == 4

    wrong_item = client.delete(
        f"/api/v1/lost-items/00000000-0000-0000-0000-000000000000/images/{created.json()['id']}",
        headers=auth_headers(reporter["access_token"]),
    )
    assert wrong_item.status_code == 404


def test_claims_are_unique_and_accepting_resolves_item(client: TestClient) -> None:
    reporter = register_and_login(client, email=unique_email())
    first = register_and_login(client, email=unique_email())
    second = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    _setup_tenant(client, reporter["access_token"], "lost-claims")
    for user in (first, second):
        join_university(client, reporter["access_token"], user["access_token"], "lost-claims")

    item = _create_item(client, reporter["access_token"], "lost-claims")
    url = f"/api/v1/lost-items/{item['id']}/claims"

    own = client.post(url, json={}, headers=auth_headers(reporter["access_token"]))
    assert own.status_code == 403
    denied = client.post(url, json={}, headers=auth_headers(outsider["access_token"]))
    assert denied.status_code == 403

    first_claim = client.post(
        url,
        json={"message": "It is mine"},
        headers=auth_headers(first["access_token"]),
    )
    assert first_claim.status_code == 201
    assert first_claim.json()["status"] == "pending"
    assert client.post(url, json={}, headers=auth_headers(first["access_token"])).status_code == 409
    second_claim = client.post(
        url, json={}, headers=auth_headers(second["access_token"])
    )
    assert second_claim.status_code == 201

    assert client.get(url, headers=auth_headers(first["access_token"])).status_code == 403
    claims = client.get(url, headers=auth_headers(reporter["access_token"])).json()
    assert len(claims) == 2
    assert {claim["status"] for claim in claims} == {"pending"}

    bad_decision = client.put(
        f"{url}/{first_claim.json()['id']}",
        json={"accept": True},
        headers=auth_headers(first["access_token"]),
    )
    assert bad_decision.status_code == 403

    accepted = client.put(
        f"{url}/{first_claim.json()['id']}",
        json={"accept": True},
        headers=auth_headers(reporter["access_token"]),
    )
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"

    detail = client.get(f"/api/v1/lost-items/{item['id']}").json()
    assert detail["status"] == "resolved"
    assert detail["resolved_at"] is not None

    final = client.get(url, headers=auth_headers(reporter["access_token"])).json()
    assert {claim["status"] for claim in final} == {"accepted", "rejected"}
    assert client.post(url, json={}, headers=auth_headers(first["access_token"])).status_code == 409
    assert client.put(
        f"{url}/{first_claim.json()['id']}",
        json={"accept": False},
        headers=auth_headers(reporter["access_token"]),
    ).status_code == 409


def test_reopen_reverts_accepted_claim_and_close_rejects_pending(client: TestClient) -> None:
    reporter = register_and_login(client, email=unique_email())
    first = register_and_login(client, email=unique_email())
    second = register_and_login(client, email=unique_email())
    _setup_tenant(client, reporter["access_token"], "lost-reopen")
    for user in (first, second):
        join_university(client, reporter["access_token"], user["access_token"], "lost-reopen")
    item = _create_item(client, reporter["access_token"], "lost-reopen")
    url = f"/api/v1/lost-items/{item['id']}/claims"
    claim1 = client.post(url, json={}, headers=auth_headers(first["access_token"])).json()
    client.put(f"{url}/{claim1['id']}", json={"accept": True}, headers=auth_headers(reporter["access_token"]))
    # Reopening must revert the accepted claim so a second winner cannot emerge.
    client.patch(f"/api/v1/lost-items/{item['id']}", json={"status": "open"}, headers=auth_headers(reporter["access_token"]))
    claims = client.get(url, headers=auth_headers(reporter["access_token"])).json()
    assert {c["status"] for c in claims} == {"rejected"}
    claim2 = client.post(url, json={}, headers=auth_headers(second["access_token"])).json()
    client.patch(f"/api/v1/lost-items/{item['id']}", json={"status": "closed"}, headers=auth_headers(reporter["access_token"]))
    claims = client.get(url, headers=auth_headers(reporter["access_token"])).json()
    assert {c["status"] for c in claims} == {"rejected"}  # pending rejected on close, not stranded


def test_direct_resolution_and_reopening(client: TestClient) -> None:
    reporter = register_and_login(client, email=unique_email())
    claimant = register_and_login(client, email=unique_email())
    _setup_tenant(client, reporter["access_token"], "lost-resolve")
    join_university(client, reporter["access_token"], claimant["access_token"], "lost-resolve")

    item = _create_item(client, reporter["access_token"], "lost-resolve")
    client.post(
        f"/api/v1/lost-items/{item['id']}/claims",
        json={},
        headers=auth_headers(claimant["access_token"]),
    ).json()["id"]

    denied = client.post(
        f"/api/v1/lost-items/{item['id']}/resolve",
        headers=auth_headers(claimant["access_token"]),
    )
    assert denied.status_code == 403

    resolved = client.post(
        f"/api/v1/lost-items/{item['id']}/resolve",
        headers=auth_headers(reporter["access_token"]),
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert client.post(
        f"/api/v1/lost-items/{item['id']}/resolve",
        headers=auth_headers(reporter["access_token"]),
    ).status_code == 409
    claim = client.get(
        f"/api/v1/lost-items/{item['id']}/claims",
        headers=auth_headers(reporter["access_token"]),
    ).json()[0]
    assert claim["status"] == "rejected"

    close_resolved = client.patch(
        f"/api/v1/lost-items/{item['id']}",
        json={"status": "closed"},
        headers=auth_headers(reporter["access_token"]),
    )
    assert close_resolved.status_code == 409

    reopened = client.patch(
        f"/api/v1/lost-items/{item['id']}",
        json={"status": "open"},
        headers=auth_headers(reporter["access_token"]),
    )
    assert reopened.status_code == 200
    assert reopened.json()["resolved_at"] is None

    closed = client.patch(
        f"/api/v1/lost-items/{item['id']}",
        json={"status": "closed"},
        headers=auth_headers(reporter["access_token"]),
    )
    assert closed.status_code == 200
    assert client.get("/api/v1/lost-items?university=lost-resolve").json()["total"] == 1
    assert client.get("/api/v1/lost-items?university=lost-resolve&status=open").json()["total"] == 0
