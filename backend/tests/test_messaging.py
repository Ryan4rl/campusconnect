"""Messaging: conversations, messages and read state tests."""

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_university, join_university, register_and_login, unique_email


def _user_id(client: TestClient, token: str) -> str:
    return str(client.get("/api/v1/users/me", headers=auth_headers(token)).json()["id"])


def _setup(client: TestClient, slug: str):
    founder = register_and_login(client, email=unique_email())
    a = register_and_login(client, email=unique_email())
    b = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug=slug)
    join_university(client, founder["access_token"], a["access_token"], slug)
    join_university(client, founder["access_token"], b["access_token"], slug)
    return founder, a, b, outsider


def test_direct_conversation_is_idempotent_and_member_gated(client: TestClient) -> None:
    founder, a, b, outsider = _setup(client, "msg-direct")
    b_id = _user_id(client, b["access_token"])
    outsider_id = _user_id(client, outsider["access_token"])

    denied = client.post("/api/v1/conversations?university=msg-direct",
                         json={"participant_ids": [outsider_id]}, headers=auth_headers(a["access_token"]))
    assert denied.status_code == 403  # outsider is not a member of the tenant

    conv = client.post("/api/v1/conversations?university=msg-direct",
                       json={"participant_ids": [b_id]}, headers=auth_headers(a["access_token"]))
    assert conv.status_code == 201, conv.text
    assert conv.json()["kind"] == "direct"
    assert len(conv.json()["participants"]) == 2

    again = client.post("/api/v1/conversations?university=msg-direct",
                        json={"participant_ids": [b_id]}, headers=auth_headers(a["access_token"]))
    assert again.json()["id"] == conv.json()["id"]
    assert client.get("/api/v1/conversations", headers=auth_headers(a["access_token"])).json()["total"] == 1
    assert client.get("/api/v1/conversations").status_code == 401


def test_messages_unread_and_read_flow(client: TestClient) -> None:
    founder, a, b, outsider = _setup(client, "msg-flow")
    b_id = _user_id(client, b["access_token"])
    conv = client.post("/api/v1/conversations?university=msg-flow",
                       json={"participant_ids": [b_id]}, headers=auth_headers(a["access_token"])).json()
    url = f"/api/v1/conversations/{conv['id']}/messages"

    assert client.post(url, json={"body": "hi"}, headers=auth_headers(outsider["access_token"])).status_code == 403
    sent = client.post(url, json={"body": "Hello B"}, headers=auth_headers(a["access_token"]))
    assert sent.status_code == 201
    assert sent.json()["sender"]["full_name"] == "Ada Lovelace"
    assert "email" not in sent.json()["sender"]

    inbox = client.get("/api/v1/conversations", headers=auth_headers(b["access_token"])).json()
    assert inbox["items"][0]["unread_count"] == 1
    msgs = client.get(url, headers=auth_headers(b["access_token"])).json()
    assert msgs["total"] == 1 and msgs["items"][0]["body"] == "Hello B"

    read = client.post(f"/api/v1/conversations/{conv['id']}/read", headers=auth_headers(b["access_token"]))
    assert read.json()["unread_count"] == 0
    assert client.get(f"/api/v1/conversations/{conv['id']}", headers=auth_headers(outsider["access_token"])).status_code == 403
    assert client.get("/api/v1/conversations/00000000-0000-0000-0000-000000000000",
                      headers=auth_headers(a["access_token"])).status_code == 404


def test_group_conversation(client: TestClient) -> None:
    founder, a, b, outsider = _setup(client, "msg-group")
    founder_id = _user_id(client, founder["access_token"])
    b_id = _user_id(client, b["access_token"])
    conv = client.post("/api/v1/conversations?university=msg-group",
                       json={"participant_ids": [b_id, founder_id], "title": "Study chat"},
                       headers=auth_headers(a["access_token"]))
    assert conv.status_code == 201
    assert conv.json()["kind"] == "group"
    assert len(conv.json()["participants"]) == 3
