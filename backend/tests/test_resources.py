"""Learning resource, bookmark and rating endpoint tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    apply_to_join,
    auth_headers,
    create_course,
    create_faculty,
    create_resource,
    create_subject,
    create_university,
    join_university,
    register_and_login,
    unique_email,
)


def _setup_catalog(client: TestClient, token: str, slug: str) -> tuple[str, str]:
    create_university(client, token, slug=slug)
    faculty = create_faculty(client, token, slug)
    course = create_course(client, token, slug, faculty["id"])
    return str(course["id"]), str(faculty["id"])


def test_create_requires_membership_and_valid_tenant_references(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    course_id, _ = _setup_catalog(client, admin["access_token"], "resource-create")

    unauthenticated = client.post(
        "/api/v1/resources?university=resource-create",
        json={"course_id": course_id, "title": "Notes", "kind": "link", "url": "https://x.edu"},
    )
    assert unauthenticated.status_code == 401

    no_tenant = client.post(
        "/api/v1/resources",
        json={"course_id": course_id, "title": "Notes", "kind": "link", "url": "https://x.edu"},
        headers=auth_headers(admin["access_token"]),
    )
    assert no_tenant.status_code == 422

    denied = client.post(
        "/api/v1/resources?university=resource-create",
        json={"course_id": course_id, "title": "Notes", "kind": "link", "url": "https://x.edu"},
        headers=auth_headers(outsider["access_token"]),
    )
    assert denied.status_code == 403

    created = create_resource(client, admin["access_token"], "resource-create", course_id)
    assert created["kind"] == "link"
    assert created["title"] == "Lecture notes"
    assert created["rating_avg"] is None
    assert created["rating_count"] == 0
    assert created["is_bookmarked"] is False
    assert created["my_rating"] is None
    assert created["author"]["full_name"] == "Ada Lovelace"
    assert "email" not in created["author"]

    bad_kind = client.post(
        "/api/v1/resources?university=resource-create",
        json={"course_id": course_id, "title": "Notes", "kind": "file", "url": "https://x.edu"},
        headers=auth_headers(admin["access_token"]),
    )
    assert bad_kind.status_code == 422

    wrong_payload = client.post(
        "/api/v1/resources?university=resource-create",
        json={
            "course_id": course_id,
            "title": "Notes",
            "kind": "link",
            "url": "https://x.edu",
            "content": "unexpected",
        },
        headers=auth_headers(admin["access_token"]),
    )
    assert wrong_payload.status_code == 422

    bad_url = client.post(
        "/api/v1/resources?university=resource-create",
        json={"course_id": course_id, "title": "Notes", "kind": "link", "url": "ftp://x.edu"},
        headers=auth_headers(admin["access_token"]),
    )
    assert bad_url.status_code == 422

    cross_course = client.post(
        "/api/v1/resources?university=resource-create",
        json={
            "course_id": "00000000-0000-0000-0000-000000000000",
            "title": "Notes",
            "kind": "link",
            "url": "https://x.edu",
        },
        headers=auth_headers(admin["access_token"]),
    )
    assert cross_course.status_code == 422


def test_tags_and_subjects_must_belong_to_the_same_tenant(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    course_id, _ = _setup_catalog(client, owner["access_token"], "resource-tags-owner")
    other_course_id, _ = _setup_catalog(client, outsider["access_token"], "resource-tags-other")

    own_tag = client.post(
        "/api/v1/universities/resource-tags-owner/tags",
        json={"name": "Algorithms"},
        headers=auth_headers(owner["access_token"]),
    ).json()
    other_tag = client.post(
        "/api/v1/universities/resource-tags-other/tags",
        json={"name": "Algorithms"},
        headers=auth_headers(outsider["access_token"]),
    ).json()

    subject = create_subject(client, owner["access_token"], course_id)
    other_subject = create_subject(client, outsider["access_token"], other_course_id)

    created = create_resource(
        client,
        owner["access_token"],
        "resource-tags-owner",
        course_id,
        subject_id=subject["id"],
        tag_ids=[own_tag["id"]],
    )
    assert created["subject_id"] == subject["id"]
    assert [tag["slug"] for tag in created["tags"]] == ["algorithms"]

    foreign_tag = client.post(
        "/api/v1/resources?university=resource-tags-owner",
        json={
            "course_id": course_id,
            "title": "Foreign tag",
            "kind": "link",
            "url": "https://x.edu",
            "tag_ids": [other_tag["id"]],
        },
        headers=auth_headers(owner["access_token"]),
    )
    assert foreign_tag.status_code == 422

    foreign_subject = client.post(
        "/api/v1/resources?university=resource-tags-owner",
        json={
            "course_id": course_id,
            "title": "Foreign subject",
            "kind": "link",
            "url": "https://x.edu",
            "subject_id": other_subject["id"],
        },
        headers=auth_headers(owner["access_token"]),
    )
    assert foreign_subject.status_code == 422


def test_listing_filters_paginates_and_exposes_viewer_state(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    course_id, _ = _setup_catalog(client, admin["access_token"], "resource-list")
    join_university(client, admin["access_token"], student["access_token"], "resource-list")

    tag = client.post(
        "/api/v1/universities/resource-list/tags",
        json={"name": "Exam prep"},
        headers=auth_headers(admin["access_token"]),
    ).json()

    link = create_resource(client, admin["access_token"], "resource-list", course_id)
    text = create_resource(
        client,
        student["access_token"],
        "resource-list",
        course_id,
        kind="text",
        title="Formula sheet",
        url=None,
        content="E = mc^2",
        tag_ids=[tag["id"]],
    )
    assert text["content"] == "E = mc^2"
    assert text["url"] is None

    public = client.get("/api/v1/resources?university=resource-list")
    assert public.status_code == 200
    assert public.json()["total"] == 2
    assert {item["kind"] for item in public.json()["items"]} == {"link", "text"}

    page = client.get("/api/v1/resources?university=resource-list&limit=1&offset=1")
    assert page.json()["total"] == 2
    assert len(page.json()["items"]) == 1
    assert page.json()["limit"] == 1

    by_tag = client.get(f"/api/v1/resources?university=resource-list&tag_id={tag['id']}")
    assert [item["id"] for item in by_tag.json()["items"]] == [text["id"]]

    by_course = client.get(f"/api/v1/resources?university=resource-list&course_id={course_id}")
    assert by_course.json()["total"] == 2

    by_query = client.get("/api/v1/resources?university=resource-list&q=formula")
    assert [item["id"] for item in by_query.json()["items"]] == [text["id"]]

    viewer = client.get(
        "/api/v1/resources?university=resource-list",
        headers=auth_headers(student["access_token"]),
    )
    assert viewer.status_code == 200

    detail = client.get(f"/api/v1/resources/{link['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == link["id"]
    assert client.get("/api/v1/resources/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.get("/api/v1/resources").status_code == 422


def test_update_and_soft_delete_are_author_or_admin_scoped(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    author = register_and_login(client, email=unique_email())
    other = register_and_login(client, email=unique_email())
    foreign_admin = register_and_login(client, email=unique_email())

    course_id, _ = _setup_catalog(client, admin["access_token"], "resource-edit")
    create_university(client, foreign_admin["access_token"], slug="foreign-admin-uni")
    join_university(client, admin["access_token"], author["access_token"], "resource-edit")
    join_university(client, admin["access_token"], other["access_token"], "resource-edit")

    resource = create_resource(client, author["access_token"], "resource-edit", course_id)

    denied = client.patch(
        f"/api/v1/resources/{resource['id']}",
        json={"title": "Hacked"},
        headers=auth_headers(other["access_token"]),
    )
    assert denied.status_code == 403

    foreign = client.patch(
        f"/api/v1/resources/{resource['id']}",
        json={"title": "Hacked"},
        headers=auth_headers(foreign_admin["access_token"]),
    )
    assert foreign.status_code == 403

    patched = client.patch(
        f"/api/v1/resources/{resource['id']}",
        json={"title": "Better notes"},
        headers=auth_headers(author["access_token"]),
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Better notes"

    admin_patch = client.patch(
        f"/api/v1/resources/{resource['id']}",
        json={"kind": "text", "content": "Inline summary"},
        headers=auth_headers(admin["access_token"]),
    )
    assert admin_patch.status_code == 200
    assert admin_patch.json()["url"] is None
    assert admin_patch.json()["content"] == "Inline summary"

    deleted = client.delete(
        f"/api/v1/resources/{resource['id']}",
        headers=auth_headers(admin["access_token"]),
    )
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/resources/{resource['id']}").status_code == 404
    assert client.get("/api/v1/resources?university=resource-edit").json()["total"] == 0


def test_bookmarks_are_idempotent_and_private(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    other = register_and_login(client, email=unique_email())
    course_id, _ = _setup_catalog(client, admin["access_token"], "resource-bookmarks")
    join_university(client, admin["access_token"], student["access_token"], "resource-bookmarks")
    join_university(client, admin["access_token"], other["access_token"], "resource-bookmarks")

    resource = create_resource(client, admin["access_token"], "resource-bookmarks", course_id)
    url = f"/api/v1/resources/{resource['id']}/bookmark"

    assert client.put(url, headers=auth_headers(student["access_token"])).status_code == 204
    assert client.put(url, headers=auth_headers(student["access_token"])).status_code == 204

    mine = client.get(
        "/api/v1/users/me/bookmarks", headers=auth_headers(student["access_token"])
    )
    assert mine.status_code == 200
    assert mine.json()["total"] == 1
    assert mine.json()["items"][0]["is_bookmarked"] is True

    theirs = client.get(
        "/api/v1/users/me/bookmarks", headers=auth_headers(other["access_token"])
    )
    assert theirs.json()["total"] == 0

    assert client.get("/api/v1/users/me/bookmarks").status_code == 401
    assert client.delete(url, headers=auth_headers(student["access_token"])).status_code == 204
    assert client.get(
        "/api/v1/users/me/bookmarks", headers=auth_headers(student["access_token"])
    ).json()["total"] == 0


def test_ratings_and_downloads_require_membership(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    first = register_and_login(client, email=unique_email())
    second = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    course_id, _ = _setup_catalog(client, admin["access_token"], "resource-ratings")
    join_university(client, admin["access_token"], first["access_token"], "resource-ratings")
    join_university(client, admin["access_token"], second["access_token"], "resource-ratings")

    link = create_resource(client, admin["access_token"], "resource-ratings", course_id)
    rating_url = f"/api/v1/resources/{link['id']}/rating"

    assert client.put(
        rating_url, json={"score": 5}, headers=auth_headers(first["access_token"])
    ).status_code == 204
    assert client.put(
        rating_url, json={"score": 3}, headers=auth_headers(second["access_token"])
    ).status_code == 204
    assert client.put(
        rating_url, json={"score": 0}, headers=auth_headers(first["access_token"])
    ).status_code == 422

    rated = client.get(f"/api/v1/resources/{link['id']}")
    assert rated.json()["rating_avg"] == 4.0
    assert rated.json()["rating_count"] == 2

    mine = client.get(
        f"/api/v1/resources/{link['id']}", headers=auth_headers(first["access_token"])
    )
    assert mine.json()["my_rating"] == 5

    assert client.put(
        rating_url, json={"score": 1}, headers=auth_headers(first["access_token"])
    ).status_code == 204
    assert client.get(f"/api/v1/resources/{link['id']}").json()["rating_avg"] == 2.0
    assert client.delete(
        rating_url, headers=auth_headers(first["access_token"])
    ).status_code == 204
    assert client.get(f"/api/v1/resources/{link['id']}").json()["rating_count"] == 1

    denied_rating = client.put(
        rating_url, json={"score": 5}, headers=auth_headers(outsider["access_token"])
    )
    assert denied_rating.status_code == 403

    download_url = f"/api/v1/resources/{link['id']}/download"
    assert client.get(download_url, headers=auth_headers(outsider["access_token"])).status_code == 403

    first_download = client.get(download_url, headers=auth_headers(first["access_token"]))
    assert first_download.status_code == 200
    assert first_download.json()["url"] == link["url"]
    assert first_download.json()["download_count"] == 1
    assert client.get(download_url, headers=auth_headers(first["access_token"])).json()[
        "download_count"
    ] == 2

    text = create_resource(
        client,
        admin["access_token"],
        "resource-ratings",
        course_id,
        kind="text",
        title="Summary",
        url=None,
        content="Key points",
    )
    text_download = client.get(
        f"/api/v1/resources/{text['id']}/download",
        headers=auth_headers(first["access_token"]),
    )
    assert text_download.json()["content"] == "Key points"
