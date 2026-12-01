"""Academic catalog endpoint tests."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers,
    create_course,
    create_faculty,
    create_subject,
    create_university,
    register_and_login,
    unique_email,
)


def test_faculties_are_public_to_read_and_admin_only_to_write(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    university = create_university(client, admin["access_token"], slug="faculty-uni")

    denied = client.post(
        "/api/v1/universities/faculty-uni/faculties",
        json={"name": "Engineering", "code": "eng"},
        headers=auth_headers(student["access_token"]),
    )
    assert denied.status_code == 403

    created = client.post(
        "/api/v1/universities/faculty-uni/faculties",
        json={"name": "Engineering", "code": "eng"},
        headers=auth_headers(admin["access_token"]),
    )
    assert created.status_code == 201
    assert created.json()["code"] == "ENG"
    assert created.json()["university_id"] == university["id"]

    duplicate = client.post(
        "/api/v1/universities/faculty-uni/faculties",
        json={"name": "Engineering", "code": "ENG"},
        headers=auth_headers(admin["access_token"]),
    )
    assert duplicate.status_code == 409

    listed = client.get("/api/v1/universities/faculty-uni/faculties")
    assert listed.status_code == 200
    assert [item["name"] for item in listed.json()] == ["Engineering"]


def test_courses_are_tenant_scoped_and_paginated(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    other_admin = register_and_login(client, email=unique_email())
    create_university(client, admin["access_token"], slug="course-uni")
    create_university(client, other_admin["access_token"], slug="other-uni")

    faculty = create_faculty(client, admin["access_token"], "course-uni", code="SCI")
    other_faculty = create_faculty(client, other_admin["access_token"], "other-uni", code="SCI")

    cross_tenant = client.post(
        "/api/v1/universities/course-uni/courses",
        json={"faculty_id": other_faculty["id"], "code": "X101", "title": "Cross tenant"},
        headers=auth_headers(admin["access_token"]),
    )
    assert cross_tenant.status_code == 404

    first = create_course(client, admin["access_token"], "course-uni", faculty["id"])
    second = create_course(
        client,
        admin["access_token"],
        "course-uni",
        faculty["id"],
        code="CS102",
        title="Data Structures",
    )

    duplicate = client.post(
        "/api/v1/universities/course-uni/courses",
        json={"faculty_id": faculty["id"], "code": "CS101", "title": "Duplicate"},
        headers=auth_headers(admin["access_token"]),
    )
    assert duplicate.status_code == 409

    page = client.get("/api/v1/universities/course-uni/courses?limit=1&offset=0")
    assert page.json()["total"] == 2
    assert [item["code"] for item in page.json()["items"]] == ["CS101"]

    read = client.get(f"/api/v1/courses/{second['id']}")
    assert read.status_code == 200
    assert read.json()["title"] == "Data Structures"
    assert client.get("/api/v1/courses/00000000-0000-0000-0000-000000000000").status_code == 404
    assert first["credits"] == 3


def test_subjects_belong_to_their_course(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    student = register_and_login(client, email=unique_email())
    create_university(client, admin["access_token"], slug="subject-uni")
    faculty = create_faculty(client, admin["access_token"], "subject-uni")
    course = create_course(client, admin["access_token"], "subject-uni", faculty["id"])

    denied = client.post(
        f"/api/v1/courses/{course['id']}/subjects",
        json={"name": "Algorithms"},
        headers=auth_headers(student["access_token"]),
    )
    assert denied.status_code == 403

    subject = create_subject(client, admin["access_token"], course["id"])
    assert subject["code"] == "CS201"

    duplicate = client.post(
        f"/api/v1/courses/{course['id']}/subjects",
        json={"name": "data structures"},
        headers=auth_headers(admin["access_token"]),
    )
    assert duplicate.status_code == 409

    listed = client.get(f"/api/v1/courses/{course['id']}/subjects")
    assert [item["name"] for item in listed.json()] == ["Data Structures"]

    read = client.get(f"/api/v1/subjects/{subject['id']}")
    assert read.status_code == 200
    assert read.json()["course_id"] == course["id"]
    assert client.get("/api/v1/subjects/00000000-0000-0000-0000-000000000000").status_code == 404


def test_tags_are_university_scoped_with_generated_slugs(client: TestClient) -> None:
    admin = register_and_login(client, email=unique_email())
    create_university(client, admin["access_token"], slug="tag-uni")

    created = client.post(
        "/api/v1/universities/tag-uni/tags",
        json={"name": "Operating Systems"},
        headers=auth_headers(admin["access_token"]),
    )
    assert created.status_code == 201
    assert created.json()["slug"] == "operating-systems"

    explicit = client.post(
        "/api/v1/universities/tag-uni/tags",
        json={"name": "Databases", "slug": "db"},
        headers=auth_headers(admin["access_token"]),
    )
    assert explicit.status_code == 201
    assert explicit.json()["slug"] == "db"

    duplicate = client.post(
        "/api/v1/universities/tag-uni/tags",
        json={"name": "Databases again", "slug": "operating-systems"},
        headers=auth_headers(admin["access_token"]),
    )
    assert duplicate.status_code == 409

    invalid = client.post(
        "/api/v1/universities/tag-uni/tags",
        json={"name": "Invalid", "slug": "Not A Slug"},
        headers=auth_headers(admin["access_token"]),
    )
    assert invalid.status_code == 422

    listed = client.get("/api/v1/universities/tag-uni/tags")
    assert [item["slug"] for item in listed.json()] == ["db", "operating-systems"]


def test_admin_of_another_university_cannot_create_catalog_data(client: TestClient) -> None:
    owner = register_and_login(client, email=unique_email())
    outsider = register_and_login(client, email=unique_email())
    create_university(client, owner["access_token"], slug="owner-uni")
    create_university(client, outsider["access_token"], slug="outsider-uni")

    response = client.post(
        "/api/v1/universities/owner-uni/faculties",
        json={"name": "Law", "code": "LAW"},
        headers=auth_headers(outsider["access_token"]),
    )
    assert response.status_code == 403
