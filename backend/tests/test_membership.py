"""Join request and membership approval tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    apply_to_join,
    auth_headers,
    create_university,
    register_and_login,
    unique_email,
)


def test_join_request_approval_creates_verified_membership(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    university = create_university(
        client, founder["access_token"], slug="verified-uni", email_domain="example.edu"
    )

    applied = apply_to_join(
        client,
        student["access_token"],
        university["slug"],
        student_email="Student@Example.edu",
        message="I study computer science here.",
    )
    assert applied.status_code == 201
    assert applied.json()["status"] == "pending"
    request_id = applied.json()["id"]

    approved = client.post(
        f"/api/v1/admin/universities/{university['id']}/join-requests/{request_id}/approve",
        headers=auth_headers(founder["access_token"]),
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["reviewed_at"] is not None

    memberships = client.get(
        "/api/v1/users/me/memberships", headers=auth_headers(student["access_token"])
    ).json()
    assert len(memberships) == 1
    assert memberships[0]["role"] == "student"
    assert memberships[0]["student_verified"] is True


def test_rejection_then_reapply_is_allowed(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    university = create_university(client, founder["access_token"], slug="reject-uni")

    applied = apply_to_join(client, student["access_token"], university["slug"])
    assert applied.status_code == 201
    request_id = applied.json()["id"]

    rejected = client.post(
        f"/api/v1/admin/universities/{university['id']}/join-requests/{request_id}/reject",
        headers=auth_headers(founder["access_token"]),
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    # A rejected applicant may try again; a pending one may not.
    assert apply_to_join(client, student["access_token"], university["slug"]).status_code == 201
    assert apply_to_join(client, student["access_token"], university["slug"]).status_code == 409


def test_duplicate_pending_request_and_existing_membership_conflict(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    university = create_university(client, founder["access_token"], slug="dupe-uni")

    pending = apply_to_join(client, student["access_token"], university["slug"])
    assert pending.status_code == 201
    assert apply_to_join(client, student["access_token"], university["slug"]).status_code == 409

    approve_url = (
        f"/api/v1/admin/universities/{university['id']}"
        f"/join-requests/{pending.json()['id']}/approve"
    )
    assert client.post(approve_url, headers=auth_headers(founder["access_token"])).status_code == 200

    # An approved member cannot join again.
    assert apply_to_join(client, student["access_token"], university["slug"]).status_code == 409


def test_only_that_universitys_admin_can_review(client: TestClient) -> None:
    admin_a = register_and_login(client, email=unique_email())
    admin_b = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    uni_a = create_university(client, admin_a["access_token"], slug="uni-a")
    create_university(client, admin_b["access_token"], slug="uni-b")

    pending = apply_to_join(client, student["access_token"], uni_a["slug"])
    url = (
        f"/api/v1/admin/universities/{uni_a['id']}/join-requests/{pending.json()['id']}/approve"
    )

    # Plain student → 403. Admin of a different tenant → also 403.
    assert client.post(url, headers=auth_headers(student["access_token"])).status_code == 403
    assert client.post(url, headers=auth_headers(admin_b["access_token"])).status_code == 403

    assert client.post(url, headers=auth_headers(admin_a["access_token"])).status_code == 200


def test_student_email_domain_is_enforced(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    university = create_university(
        client, founder["access_token"], slug="domain-uni", email_domain="school.edu"
    )

    missing = apply_to_join(client, student["access_token"], university["slug"])
    assert missing.status_code == 422

    wrong_domain = apply_to_join(
        client,
        student["access_token"],
        university["slug"],
        student_email="student@example.edu",
    )
    assert wrong_domain.status_code == 422

    correct = apply_to_join(
        client,
        student["access_token"],
        university["slug"],
        student_email="student@school.edu",
    )
    assert correct.status_code == 201
    assert correct.json()["student_email"] == "student@school.edu"


def test_memberships_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/users/me/memberships").status_code == 401
