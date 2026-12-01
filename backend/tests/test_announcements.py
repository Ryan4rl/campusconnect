"""Announcements: publishing, targeting, expiry and read state tests."""

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_university, join_university, register_and_login, unique_email


def test_announcements_admin_publish_targeting_and_read(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="ann-main")
    join_university(client, founder["access_token"], student["access_token"], "ann-main")

    denied = client.post("/api/v1/announcements?university=ann-main",
                         json={"title": "Hi", "body": "Body"}, headers=auth_headers(student["access_token"]))
    assert denied.status_code == 403

    created = client.post("/api/v1/announcements?university=ann-main",
                          json={"title": "Exam week", "body": "Library open 24h", "pinned": True},
                          headers=auth_headers(founder["access_token"]))
    assert created.status_code == 201, created.text
    ann = created.json()
    assert ann["pinned"] is True and ann["is_read"] is False

    admin_only = client.post("/api/v1/announcements?university=ann-main",
                             json={"title": "Staff", "body": "Admins only", "audience": "admins"},
                             headers=auth_headers(founder["access_token"])).json()

    student_list = client.get("/api/v1/announcements?university=ann-main", headers=auth_headers(student["access_token"])).json()
    assert student_list["total"] == 1 and student_list["items"][0]["title"] == "Exam week"
    anon_list = client.get("/api/v1/announcements?university=ann-main").json()
    assert anon_list["total"] == 1  # admins-only hidden from anonymous too
    founder_list = client.get("/api/v1/announcements?university=ann-main", headers=auth_headers(founder["access_token"])).json()
    assert founder_list["total"] == 2
    assert client.get(f"/api/v1/announcements/{admin_only['id']}", headers=auth_headers(student["access_token"])).status_code == 403

    read = client.post(f"/api/v1/announcements/{ann['id']}/read", headers=auth_headers(student["access_token"]))
    assert read.json()["is_read"] is True
    assert client.post(f"/api/v1/announcements/{ann['id']}/read", headers=auth_headers(outsider["access_token"])).status_code == 403
    again = client.post(f"/api/v1/announcements/{ann['id']}/read", headers=auth_headers(student["access_token"]))
    assert again.json()["is_read"] is True  # idempotent

    patched = client.patch(f"/api/v1/announcements/{ann['id']}", json={"title": "Exam week updated"},
                           headers=auth_headers(founder["access_token"]))
    assert patched.json()["title"] == "Exam week updated"
    assert client.patch(f"/api/v1/announcements/{ann['id']}", json={"title": "Hijack"},
                        headers=auth_headers(student["access_token"])).status_code == 403
    assert client.delete(f"/api/v1/announcements/{admin_only['id']}", headers=auth_headers(founder["access_token"])).status_code == 204
    assert client.get(f"/api/v1/announcements/{admin_only['id']}", headers=auth_headers(founder["access_token"])).status_code == 404


def test_restricted_announcements_do_not_leak(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="ann-leak")
    join_university(client, founder["access_token"], student["access_token"], "ann-leak")

    secret = client.post("/api/v1/announcements?university=ann-leak",
                         json={"title": "Admins only", "body": "Secret body", "audience": "admins"},
                         headers=auth_headers(founder["access_token"])).json()
    # Anonymous must not fetch a restricted announcement by id (previously 200).
    assert client.get(f"/api/v1/announcements/{secret['id']}").status_code in (403, 404)
    # Fan-out must respect audience: the student gets no notification for it.
    inbox = client.get("/api/v1/notifications", headers=auth_headers(student["access_token"])).json()
    assert inbox["total"] == 0
    # Expired announcements are not fetchable by id either.
    expired = client.post("/api/v1/announcements?university=ann-leak",
                          json={"title": "Gone", "body": "Old", "expires_at": "2020-01-01T00:00:00+00:00"},
                          headers=auth_headers(founder["access_token"]))
    assert expired.status_code == 422  # past expiry rejected at creation now


def test_expired_announcements_are_hidden(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="ann-exp")
    client.post("/api/v1/announcements?university=ann-exp",
                json={"title": "Old", "body": "Expired", "expires_at": "2020-01-01T00:00:00+00:00"},
                headers=auth_headers(founder["access_token"]))
    live = client.post("/api/v1/announcements?university=ann-exp",
                       json={"title": "Live", "body": "Current", "expires_at": "2999-01-01T00:00:00+00:00"},
                       headers=auth_headers(founder["access_token"]))
    assert live.status_code == 201
    listed = client.get("/api/v1/announcements?university=ann-exp").json()
    assert listed["total"] == 1 and listed["items"][0]["title"] == "Live"
    naive = client.post("/api/v1/announcements?university=ann-exp",
                        json={"title": "Naive", "body": "No tz", "expires_at": "2999-01-01T00:00:00"},
                        headers=auth_headers(founder["access_token"]))
    assert naive.status_code == 422
