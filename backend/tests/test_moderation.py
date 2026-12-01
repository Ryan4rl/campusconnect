"""Moderation & Admin: reports, resolution, suspension and audit log."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers, create_course, create_faculty, create_resource, create_university,
    join_university, register_and_login, unique_email,
)


def _uid(client: TestClient, token: str) -> str:
    return str(client.get("/api/v1/users/me", headers=auth_headers(token)).json()["id"])


def test_reports_resolution_suspension_and_audit(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    author = register_and_login(client, email=unique_email())
    reporter = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    university = create_university(client, founder["access_token"], slug="mod-main")
    faculty = create_faculty(client, founder["access_token"], "mod-main")
    course = create_course(client, founder["access_token"], "mod-main", faculty["id"])
    join_university(client, founder["access_token"], author["access_token"], "mod-main")
    join_university(client, founder["access_token"], reporter["access_token"], "mod-main")
    resource = create_resource(client, author["access_token"], "mod-main", course["id"], title="Spam notes")

    denied = client.post("/api/v1/reports?university=mod-main",
                         json={"target_type": "resource", "target_id": resource["id"], "reason": "Spam"},
                         headers=auth_headers(outsider["access_token"]))
    assert denied.status_code == 403
    missing = client.post("/api/v1/reports?university=mod-main",
                          json={"target_type": "resource", "target_id": "00000000-0000-0000-0000-000000000000", "reason": "Spam"},
                          headers=auth_headers(reporter["access_token"]))
    assert missing.status_code == 404

    report = client.post("/api/v1/reports?university=mod-main",
                         json={"target_type": "resource", "target_id": resource["id"], "reason": "Spam links"},
                         headers=auth_headers(reporter["access_token"]))
    assert report.status_code == 201, report.text
    assert report.json()["status"] == "open"

    assert client.get("/api/v1/admin/reports?university=mod-main", headers=auth_headers(reporter["access_token"])).status_code == 403
    listed = client.get("/api/v1/admin/reports?university=mod-main", headers=auth_headers(founder["access_token"])).json()
    assert listed["total"] == 1

    resolved = client.post(f"/api/v1/admin/reports/{report.json()['id']}/resolve",
                           json={"action": "remove_content", "note": "Removed spam"},
                           headers=auth_headers(founder["access_token"]))
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["action"] == "remove_content"
    assert client.get(f"/api/v1/resources/{resource['id']}").status_code == 404
    assert client.post(f"/api/v1/admin/reports/{report.json()['id']}/resolve",
                       json={"action": "dismiss"}, headers=auth_headers(founder["access_token"])).status_code == 409

    author_id = _uid(client, author["access_token"])
    suspended = client.post(f"/api/v1/admin/universities/{university['id']}/users/{author_id}/suspend",
                            json={"reason": "Repeated spam"}, headers=auth_headers(founder["access_token"]))
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"
    assert client.post(f"/api/v1/admin/universities/{university['id']}/users/{author_id}/suspend",
                       json={}, headers=auth_headers(founder["access_token"])).status_code == 409
    # Suspended members can no longer write in the tenant.
    blocked = client.post("/api/v1/lost-items?university=mod-main",
                          json={"kind": "lost", "title": "Keys", "category": "keys", "location": "Hall", "occurred_at": "2026-11-30T09:00:00+00:00"},
                          headers=auth_headers(author["access_token"]))
    assert blocked.status_code == 403

    logs = client.get("/api/v1/admin/audit-logs?university=mod-main", headers=auth_headers(founder["access_token"])).json()
    assert logs["total"] == 2
    assert {log["action"] for log in logs["items"]} == {"report.remove_content", "user.suspend"}
    assert client.get("/api/v1/admin/audit-logs?university=mod-main", headers=auth_headers(reporter["access_token"])).status_code == 403


def test_moderation_closed_content_leaves_search_and_suspend_guards(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    reporter = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="mod-search")
    join_university(client, founder["access_token"], reporter["access_token"], "mod-search")
    item = client.post("/api/v1/lost-items?university=mod-search",
                       json={"kind": "found", "title": "Searchable umbrella", "category": "misc", "location": "Gate", "occurred_at": "2026-11-30T09:00:00+00:00"},
                       headers=auth_headers(founder["access_token"])).json()
    assert client.get("/api/v1/search?university=mod-search&q=Searchable").json()["total"] == 1
    # A literal % must not act as a wildcard.
    assert client.get("/api/v1/search?university=mod-search&q=%25").json()["total"] == 0
    report = client.post("/api/v1/reports?university=mod-search",
                         json={"target_type": "lost_item", "target_id": item["id"], "reason": "Bad"},
                         headers=auth_headers(reporter["access_token"])).json()
    client.post(f"/api/v1/admin/reports/{report['id']}/resolve", json={"action": "remove_content"},
                headers=auth_headers(founder["access_token"]))
    assert client.get("/api/v1/search?university=mod-search&q=Searchable").json()["total"] == 0
    # Unknown message/announcement targets are rejected, not silently accepted.
    bogus = client.post("/api/v1/reports?university=mod-search",
                        json={"target_type": "message", "target_id": "00000000-0000-0000-0000-000000000000", "reason": "Bad"},
                        headers=auth_headers(reporter["access_token"]))
    assert bogus.status_code == 404
    # An admin cannot suspend themselves.
    founder_id = client.get("/api/v1/users/me", headers=auth_headers(founder["access_token"])).json()["id"]
    uni = client.get("/api/v1/universities/mod-search").json()
    assert client.post(f"/api/v1/admin/universities/{uni['id']}/users/{founder_id}/suspend",
                       json={}, headers=auth_headers(founder["access_token"])).status_code in (403, 409)


def test_dismiss_keeps_content(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    reporter = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="mod-dismiss")
    join_university(client, founder["access_token"], reporter["access_token"], "mod-dismiss")
    item = client.post("/api/v1/lost-items?university=mod-dismiss",
                       json={"kind": "found", "title": "Umbrella", "category": "misc", "location": "Gate", "occurred_at": "2026-11-30T09:00:00+00:00"},
                       headers=auth_headers(founder["access_token"])).json()
    report = client.post("/api/v1/reports?university=mod-dismiss",
                         json={"target_type": "lost_item", "target_id": item["id"], "reason": "Looks suspicious"},
                         headers=auth_headers(reporter["access_token"])).json()
    resolved = client.post(f"/api/v1/admin/reports/{report['id']}/resolve",
                           json={"action": "dismiss"}, headers=auth_headers(founder["access_token"]))
    assert resolved.status_code == 200
    assert client.get(f"/api/v1/lost-items/{item['id']}").json()["status"] == "open"
    open_list = client.get("/api/v1/admin/reports?university=mod-dismiss&status=open", headers=auth_headers(founder["access_token"])).json()
    assert open_list["total"] == 0
