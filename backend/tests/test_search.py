"""Search & Discovery across resources, groups, lost items and services."""

from fastapi.testclient import TestClient

from tests.conftest import (
    auth_headers, create_course, create_faculty, create_resource, create_university,
    join_university, register_and_login, unique_email,
)


def test_search_across_slices(client: TestClient) -> None:
    founder = register_and_login(client, email=unique_email())
    member = register_and_login(client, email=unique_email())
    create_university(client, founder["access_token"], slug="search-main")
    faculty = create_faculty(client, founder["access_token"], "search-main")
    course = create_course(client, founder["access_token"], "search-main", faculty["id"])
    join_university(client, founder["access_token"], member["access_token"], "search-main")

    create_resource(client, member["access_token"], "search-main", course["id"], title="Calculus notes pack")
    group = client.post("/api/v1/study/groups?university=search-main",
                        json={"name": "Calculus crew", "course_id": course["id"]},
                        headers=auth_headers(member["access_token"]))
    assert group.status_code == 201, group.text
    client.post("/api/v1/lost-items?university=search-main",
                json={"kind": "lost", "title": "Calculus textbook", "category": "books", "location": "Hall", "occurred_at": "2026-11-30T09:00:00+00:00"},
                headers=auth_headers(member["access_token"]))
    category = client.post("/api/v1/service-categories?university=search-main",
                           json={"name": "Tutoring"}, headers=auth_headers(founder["access_token"])).json()
    client.post("/api/v1/services?university=search-main",
                json={"category_id": category["id"], "title": "Calculus tutoring", "description": "Exam prep"},
                headers=auth_headers(member["access_token"]))

    all_hits = client.get("/api/v1/search?university=search-main&q=calculus").json()
    assert all_hits["total"] == 4
    assert {r["type"] for r in all_hits["results"]} == {"resources", "groups", "lost", "services"}
    only = client.get("/api/v1/search?university=search-main&q=calculus&type=resources").json()
    assert only["total"] == 1 and only["results"][0]["title"] == "Calculus notes pack"
    assert client.get("/api/v1/search?university=search-main&q=zzzz").json()["total"] == 0
    assert client.get("/api/v1/search?q=calculus").status_code == 422
    assert client.get("/api/v1/search?university=search-main&q=calculus&type=bogus").status_code == 422
    page = client.get("/api/v1/search?university=search-main&q=calculus&limit=2&offset=2").json()
    assert page["total"] == 4 and len(page["results"]) == 2

    # Soft-deleted resources drop out of search.
    listed = client.get("/api/v1/resources?university=search-main").json()["items"]
    client.delete(f"/api/v1/resources/{listed[0]['id']}", headers=auth_headers(member["access_token"]))
    assert client.get("/api/v1/search?university=search-main&q=calculus").json()["total"] == 3
