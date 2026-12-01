"""Study partner ads, groups, join requests and sessions endpoint tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers,
    create_course,
    create_faculty,
    create_university,
    join_university,
    register_and_login,
    unique_email,
)

FUTURE = "2026-12-10T10:00:00+00:00"
LATER = "2026-12-10T12:00:00+00:00"


def _setup_tenant(client: TestClient, token: str, slug: str) -> str:
    create_university(client, token, slug=slug)
    faculty = create_faculty(client, token, slug)
    course = create_course(client, token, slug, faculty["id"])
    return str(course["id"])


def _post_ad(
    client: TestClient, token: str, slug: str, course_id: str, **overrides: object
) -> dict:
    payload = {
        "course_id": course_id,
        "topic": "Calculus study partner",
        "message": "Weekly problem solving",
        "mode": "online",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/study/partners?university={slug}",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def _create_group(
    client: TestClient, token: str, slug: str, course_id: str, **overrides: object
) -> dict:
    payload = {"course_id": course_id, "name": "Calculus crew", "capacity": 3}
    payload.update(overrides)
    response = client.post(
        f"/api/v1/study/groups?university={slug}",
        json=payload,
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def test_partner_ads_require_membership_and_validate_references(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    member = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    course_id = _setup_tenant(client, owner["access_token"], "study-ads")

    no_tenant = client.post(
        "/api/v1/study/partners",
        json={"topic": "Notes", "mode": "online"},
        headers=auth_headers(owner["access_token"]),
    )
    assert no_tenant.status_code == 422

    denied = client.post(
        "/api/v1/study/partners?university=study-ads",
        json={"topic": "Notes", "mode": "online"},
        headers=auth_headers(outsider["access_token"]),
    )
    assert denied.status_code == 403

    join_university(client, owner["access_token"], member["access_token"], "study-ads")
    ad = _post_ad(client, member["access_token"], "study-ads", course_id)
    assert ad["status"] == "open"
    assert ad["response_count"] == 0
    assert ad["author"]["full_name"] == "Ada Lovelace"
    assert "email" not in ad["author"]

    cross_course = client.post(
        "/api/v1/study/partners?university=study-ads",
        json={
            "course_id": "00000000-0000-0000-0000-000000000000",
            "topic": "Notes",
            "mode": "online",
        },
        headers=auth_headers(member["access_token"]),
    )
    assert cross_course.status_code == 422

    bad_mode = client.post(
        "/api/v1/study/partners?university=study-ads",
        json={"topic": "Notes", "mode": "telepathy"},
        headers=auth_headers(member["access_token"]),
    )
    assert bad_mode.status_code == 422

    listed = client.get("/api/v1/study/partners?university=study-ads&mode=online")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == ad["id"]
    assert client.get(f"/api/v1/study/partners/{ad['id']}").json()["id"] == ad["id"]

    denied_patch = client.patch(
        f"/api/v1/study/partners/{ad['id']}",
        json={"topic": "Hijacked"},
        headers=auth_headers(owner["access_token"]),
    )
    assert denied_patch.status_code == 403

    patched = client.patch(
        f"/api/v1/study/partners/{ad['id']}",
        json={"status": "closed"},
        headers=auth_headers(member["access_token"]),
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "closed"
    assert patched.json()["closed_at"] is not None


def test_partner_responses_are_unique_and_decision_closes_ad(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    first = register_and_login(client, email=unique_email())
    second = register_and_login(client, email=unique_email())
    course_id = _setup_tenant(client, owner["access_token"], "study-responses")
    for user in (first, second):
        join_university(client, owner["access_token"], user["access_token"], "study-responses")

    ad = _post_ad(client, owner["access_token"], "study-responses", course_id)
    url = f"/api/v1/study/partners/{ad['id']}/responses"

    own = client.post(
        url, json={"message": "Me!"}, headers=auth_headers(owner["access_token"])
    )
    assert own.status_code == 403

    first_response = client.post(
        url, json={"message": "I'm in"}, headers=auth_headers(first["access_token"])
    )
    assert first_response.status_code == 201
    duplicate = client.post(url, json={}, headers=auth_headers(first["access_token"]))
    assert duplicate.status_code == 409
    second_response = client.post(
        url, json={}, headers=auth_headers(second["access_token"])
    )
    assert second_response.status_code == 201

    assert client.get(url, headers=auth_headers(first["access_token"])).status_code == 403
    responses = client.get(url, headers=auth_headers(owner["access_token"])).json()
    assert len(responses) == 2
    assert {item["status"] for item in responses} == {"pending"}

    bad_decision = client.put(
        f"{url}/{first_response.json()['id']}",
        json={"accept": True},
        headers=auth_headers(first["access_token"]),
    )
    assert bad_decision.status_code == 403

    accepted = client.put(
        f"{url}/{first_response.json()['id']}",
        json={"accept": True},
        headers=auth_headers(owner["access_token"]),
    )
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    assert client.get(f"/api/v1/study/partners/{ad['id']}").json()["status"] == "closed"

    final = client.get(url, headers=auth_headers(owner["access_token"])).json()
    assert {item["status"] for item in final} == {"accepted", "declined"}
    assert client.get(f"/api/v1/study/partners/{ad['id']}").json()["response_count"] == 2

    late = client.post(url, json={}, headers=auth_headers(first["access_token"]))
    assert late.status_code == 409
    again = client.put(
        f"{url}/{first_response.json()['id']}",
        json={"accept": False},
        headers=auth_headers(owner["access_token"]),
    )
    assert again.status_code == 409


def test_groups_join_requests_and_capacity(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    applicant = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    course_id = _setup_tenant(client, owner["access_token"], "study-groups")

    denied = client.post(
        "/api/v1/study/groups?university=study-groups",
        json={"name": "Denied"},
        headers=auth_headers(outsider["access_token"]),
    )
    assert denied.status_code == 403

    join_university(client, owner["access_token"], applicant["access_token"], "study-groups")
    group = _create_group(client, owner["access_token"], "study-groups", course_id)
    assert group["member_count"] == 1
    assert group["is_active"] is True

    members = client.get(f"/api/v1/study/groups/{group['id']}/members").json()
    assert len(members) == 1
    assert members[0]["role"] == "owner"

    wrong_patch = client.patch(
        f"/api/v1/study/groups/{group['id']}",
        json={"name": "Taken"},
        headers=auth_headers(applicant["access_token"]),
    )
    assert wrong_patch.status_code == 403

    url = f"/api/v1/study/groups/{group['id']}/join-requests"
    request = client.post(
        url, json={"message": "Let me join"}, headers=auth_headers(applicant["access_token"])
    )
    assert request.status_code == 201
    assert request.json()["status"] == "pending"
    assert client.post(url, json={}, headers=auth_headers(applicant["access_token"])).status_code == 409
    assert client.get(url, headers=auth_headers(applicant["access_token"])).status_code == 403

    pending = client.get(url, headers=auth_headers(owner["access_token"])).json()
    assert len(pending) == 1
    request_id = pending[0]["id"]

    denied_decision = client.put(
        f"{url}/{request_id}",
        json={"accept": True},
        headers=auth_headers(applicant["access_token"]),
    )
    assert denied_decision.status_code == 403

    approved = client.put(
        f"{url}/{request_id}",
        json={"accept": True},
        headers=auth_headers(owner["access_token"]),
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    members = client.get(f"/api/v1/study/groups/{group['id']}/members").json()
    assert len(members) == 2
    assert client.get(f"/api/v1/study/groups/{group['id']}").json()["member_count"] == 2

    assert client.put(
        f"{url}/{request_id}",
        json={"accept": False},
        headers=auth_headers(owner["access_token"]),
    ).status_code == 409
    assert client.post(url, json={}, headers=auth_headers(applicant["access_token"])).status_code == 409

    # Owner leaving promotes the applicant; the group remains active.
    left = client.delete(
        f"/api/v1/study/groups/{group['id']}/members/me",
        headers=auth_headers(owner["access_token"]),
    )
    assert left.status_code == 204
    applicant_id = client.get(
        "/api/v1/users/me", headers=auth_headers(applicant["access_token"])
    ).json()["id"]
    members = client.get(f"/api/v1/study/groups/{group['id']}/members").json()
    assert len(members) == 1
    assert members[0]["user"]["id"] == applicant_id
    assert members[0]["role"] == "owner"

    # Now the promoted owner can manage the group.
    patched = client.patch(
        f"/api/v1/study/groups/{group['id']}",
        json={"capacity": 5},
        headers=auth_headers(applicant["access_token"]),
    )
    assert patched.status_code == 200
    assert patched.json()["capacity"] == 5


def test_group_capacity_and_deactivation(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    member = register_and_login(client, email=unique_email())
    applicant = register_and_login(client, email=unique_email())
    late = register_and_login(client, email=unique_email())
    course_id = _setup_tenant(client, owner["access_token"], "study-capacity")
    for user in (member, applicant, late):
        join_university(client, owner["access_token"], user["access_token"], "study-capacity")
    group = _create_group(
        client, owner["access_token"], "study-capacity", course_id, capacity=2
    )
    url = f"/api/v1/study/groups/{group['id']}/join-requests"

    member_request = client.post(
        url, json={}, headers=auth_headers(member["access_token"])
    ).json()["id"]
    assert client.put(
        f"{url}/{member_request}",
        json={"accept": True},
        headers=auth_headers(owner["access_token"]),
    ).status_code == 200

    # Two members now fill the group, so a third application cannot be approved.
    applicant_request = client.post(
        url, json={}, headers=auth_headers(applicant["access_token"])
    ).json()["id"]
    assert client.put(
        f"{url}/{applicant_request}",
        json={"accept": True},
        headers=auth_headers(owner["access_token"]),
    ).status_code == 409

    deactivated = client.patch(
        f"/api/v1/study/groups/{group['id']}",
        json={"is_active": False},
        headers=auth_headers(owner["access_token"]),
    )
    assert deactivated.status_code == 200
    assert client.get("/api/v1/study/groups?university=study-capacity").json()["total"] == 0
    assert (
        client.get(
            "/api/v1/study/groups?university=study-capacity&include_inactive=true"
        ).json()["total"]
        == 1
    )
    assert client.post(url, json={}, headers=auth_headers(late["access_token"])).status_code == 409


def test_sessions_require_membership_and_valid_time_window(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    member = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    course_id = _setup_tenant(client, owner["access_token"], "study-sessions")
    join_university(client, owner["access_token"], member["access_token"], "study-sessions")
    group = _create_group(client, owner["access_token"], "study-sessions", course_id)
    url = f"/api/v1/study/groups/{group['id']}/sessions"

    denied = client.post(
        url,
        json={"title": "Revision", "starts_at": FUTURE, "ends_at": LATER},
        headers=auth_headers(outsider["access_token"]),
    )
    assert denied.status_code == 403

    naive = client.post(
        url,
        json={
            "title": "Revision",
            "starts_at": "2026-12-10T10:00:00",
            "ends_at": LATER,
        },
        headers=auth_headers(owner["access_token"]),
    )
    assert naive.status_code == 422

    backwards = client.post(
        url,
        json={"title": "Revision", "starts_at": LATER, "ends_at": FUTURE},
        headers=auth_headers(owner["access_token"]),
    )
    assert backwards.status_code == 422

    session = client.post(
        url,
        json={
            "title": "Revision",
            "starts_at": FUTURE,
            "ends_at": LATER,
            "location": "Library",
        },
        headers=auth_headers(owner["access_token"]),
    )
    assert session.status_code == 201, session.text
    session_id = session.json()["id"]
    assert session.json()["location"] == "Library"

    listed = client.get(url)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    creator_patch = client.patch(
        f"{url}/{session_id}",
        json={"title": "Changed by creator"},
        headers=auth_headers(owner["access_token"]),
    )
    assert creator_patch.status_code == 200

    other_patch = client.patch(
        f"{url}/{session_id}",
        json={"title": "Not allowed"},
        headers=auth_headers(member["access_token"]),
    )
    assert other_patch.status_code == 403

    wrong_window = client.patch(
        f"{url}/{session_id}",
        json={"starts_at": LATER, "ends_at": FUTURE},
        headers=auth_headers(owner["access_token"]),
    )
    assert wrong_window.status_code == 422

    assert (
        client.delete(
            f"{url}/{session_id}", headers=auth_headers(owner["access_token"])
        ).status_code
        == 204
    )
    assert client.get(url).json()["total"] == 0
