import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "test.db"), "TESTING": True})
    return app.test_client()


def make(client, **overrides):
    payload = {"company": "Acme", "role": "Software Engineer", "applied_date": "2026-12-01"}
    payload.update(overrides)
    return client.post("/api/applications", json=payload)


def test_create_and_get(client):
    res = make(client)
    assert res.status_code == 201
    body = res.get_json()
    assert body["company"] == "Acme"
    assert body["status"] == "applied"

    fetched = client.get(f"/api/applications/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.get_json()["role"] == "Software Engineer"


def test_create_requires_company_and_role(client):
    res = client.post("/api/applications", json={"company": "  "})
    assert res.status_code == 422
    details = res.get_json()["details"]
    assert "company" in details and "role" in details


def test_rejects_bad_status_and_date(client):
    res = make(client, status="ghosted", applied_date="12/01/2026")
    assert res.status_code == 422
    details = res.get_json()["details"]
    assert "status" in details and "applied_date" in details


def test_rejects_non_json_body(client):
    res = client.post("/api/applications", data="nope", content_type="text/plain")
    assert res.status_code == 422


def test_list_filter_search_and_sort(client):
    make(client, company="Zeta", role="Backend Dev", status="interview", applied_date="2026-11-01")
    make(client, company="Alpha", role="Data Analyst", status="applied", applied_date="2026-12-05")
    make(client, company="Mid", role="Backend Intern", status="applied", applied_date="2026-12-01")

    assert len(client.get("/api/applications").get_json()) == 3

    interviews = client.get("/api/applications?status=interview").get_json()
    assert [a["company"] for a in interviews] == ["Zeta"]

    backend = client.get("/api/applications?q=backend&sort=company").get_json()
    assert [a["company"] for a in backend] == ["Mid", "Zeta"]

    newest = client.get("/api/applications?sort=newest").get_json()
    assert newest[0]["company"] == "Alpha"

    assert client.get("/api/applications?status=bogus").status_code == 400
    assert client.get("/api/applications?sort=bogus").status_code == 400


def test_partial_update(client):
    app_id = make(client).get_json()["id"]
    res = client.patch(f"/api/applications/{app_id}", json={"status": "offer", "notes": "Great call"})
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "offer"
    assert body["notes"] == "Great call"
    assert body["company"] == "Acme"


def test_update_validation_and_missing(client):
    app_id = make(client).get_json()["id"]
    assert client.patch(f"/api/applications/{app_id}", json={"status": "nope"}).status_code == 422
    assert client.patch(f"/api/applications/{app_id}", json={}).status_code == 400
    assert client.patch("/api/applications/999", json={"status": "offer"}).status_code == 404


def test_delete(client):
    app_id = make(client).get_json()["id"]
    assert client.delete(f"/api/applications/{app_id}").status_code == 204
    assert client.get(f"/api/applications/{app_id}").status_code == 404
    assert client.delete(f"/api/applications/{app_id}").status_code == 404


def test_stats(client):
    make(client, status="wishlist")
    make(client, status="applied")
    make(client, status="applied")
    make(client, status="interview")
    make(client, status="rejected")

    stats = client.get("/api/stats").get_json()
    assert stats["total"] == 5
    assert stats["submitted"] == 4
    assert stats["by_status"]["applied"] == 2
    assert stats["response_rate_percent"] == 50.0


def test_stats_empty(client):
    stats = client.get("/api/stats").get_json()
    assert stats["total"] == 0
    assert stats["response_rate_percent"] == 0.0


def test_index_page_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Job Application Tracker" in res.data
