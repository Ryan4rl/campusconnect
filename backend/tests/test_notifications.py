"""Notifications: fan-out from messaging/announcements, read state, preferences."""

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_university, join_university, register_and_login, unique_email


def _uid(client: TestClient, token: str) -> str:
    return str(client.get("/api/v1/users/me", headers=auth_headers(token)).json()["id"])


def test_message_and_announcement_fanout_and_preferences(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    a = register_and_login(client, email=unique_email())
    b = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="notif-main")
    join_university(client, founder["access_token"], a["access_token"], "notif-main")
    join_university(client, founder["access_token"], b["access_token"], "notif-main")

    conv = client.post("/api/v1/conversations?university=notif-main",
                       json={"participant_ids": [_uid(client, b["access_token"])]},
                       headers=auth_headers(a["access_token"])).json()
    client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"body": "Ping"},
                headers=auth_headers(a["access_token"]))

    inbox = client.get("/api/v1/notifications", headers=auth_headers(b["access_token"])).json()
    assert inbox["total"] == 1
    assert inbox["items"][0]["type"] == "message"
    assert inbox["items"][0]["read_at"] is None
    assert client.get("/api/v1/notifications").status_code == 401
    nid = inbox["items"][0]["id"]
    assert client.post(f"/api/v1/notifications/{nid}/read", headers=auth_headers(a["access_token"])).status_code == 404
    read = client.post(f"/api/v1/notifications/{nid}/read", headers=auth_headers(b["access_token"]))
    assert read.json()["read_at"] is not None
    assert client.get("/api/v1/notifications?unread_only=true", headers=auth_headers(b["access_token"])).json()["total"] == 0

    prefs = client.get("/api/v1/users/me/notification-preferences", headers=auth_headers(b["access_token"])).json()
    assert prefs == {"messages_enabled": True, "announcements_enabled": True, "service_requests_enabled": True}
    client.patch("/api/v1/users/me/notification-preferences", json={"messages_enabled": False},
                 headers=auth_headers(b["access_token"]))
    client.post(f"/api/v1/conversations/{conv['id']}/messages", json={"body": "Again"},
                headers=auth_headers(a["access_token"]))
    assert client.get("/api/v1/notifications", headers=auth_headers(b["access_token"])).json()["total"] == 1

    client.post("/api/v1/announcements?university=notif-main",
                json={"title": "News", "body": "Hello all"}, headers=auth_headers(founder["access_token"]))
    ann_inbox = client.get("/api/v1/notifications", headers=auth_headers(b["access_token"])).json()
    assert ann_inbox["total"] == 2  # announcement pref still enabled
    result = client.post("/api/v1/notifications/read-all", headers=auth_headers(b["access_token"])).json()
    assert result["updated"] == 1
    assert client.get("/api/v1/notifications?unread_only=true", headers=auth_headers(b["access_token"])).json()["total"] == 0
