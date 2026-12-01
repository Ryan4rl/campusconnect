"""Media & Files: asset registry, validation and owner-scoped deletes."""

from fastapi.testclient import TestClient

from tests.conftest import auth_headers, create_university, join_university, register_and_login, unique_email


def test_media_registry_flow(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    owner = register_and_login(client, email=unique_email())
    other = register_and_login(client, email=unique_email())
    university = create_university(client, founder["access_token"], slug="media-main")
    join_university(client, founder["access_token"], owner["access_token"], "media-main")

    assert client.post("/api/v1/uploads", json={"filename": "a.png", "url": "https://x.edu/a.png", "content_type": "image/png"}).status_code == 401
    bad_url = client.post("/api/v1/uploads", json={"filename": "a.png", "url": "ftp://x.edu/a.png", "content_type": "image/png"},
                          headers=auth_headers(owner["access_token"]))
    assert bad_url.status_code == 422
    bad_type = client.post("/api/v1/uploads", json={"filename": "a.exe", "url": "https://x.edu/a.exe", "content_type": "application/x-msdownload"},
                           headers=auth_headers(owner["access_token"]))
    assert bad_type.status_code == 422

    denied_tenant = client.post("/api/v1/uploads",
                                json={"filename": "a.png", "url": "https://x.edu/a.png", "content_type": "image/png", "university_id": university["id"]},
                                headers=auth_headers(other["access_token"]))
    assert denied_tenant.status_code == 403

    created = client.post("/api/v1/uploads",
                          json={"filename": "notes.pdf", "url": "https://x.edu/notes.pdf", "content_type": "application/pdf", "size_bytes": 1234, "university_id": university["id"]},
                          headers=auth_headers(owner["access_token"]))
    assert created.status_code == 201, created.text
    asset = created.json()
    assert asset["owner"]["full_name"] == "Ada Lovelace"
    assert client.get(f"/api/v1/media/{asset['id']}").json()["filename"] == "notes.pdf"
    assert client.get("/api/v1/media/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.get("/api/v1/users/me/media", headers=auth_headers(owner["access_token"])).json()["total"] == 1

    assert client.delete(f"/api/v1/media/{asset['id']}", headers=auth_headers(other["access_token"])).status_code == 403
    assert client.delete(f"/api/v1/media/{asset['id']}", headers=auth_headers(owner["access_token"])).status_code == 204
    assert client.get(f"/api/v1/media/{asset['id']}").status_code == 404
