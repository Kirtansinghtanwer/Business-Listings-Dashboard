import pytest
from rest_framework.test import APIClient

from listings.models import Listing

pytestmark = pytest.mark.django_db

SAMPLE = {
    "business_name": "Demo Cafe",
    "category": "Restaurant",
    "city": "Indore",
    "address": "Vijay Nagar, Indore",
    "phone": "+91 9876543210",
    "source": "Manual Entry",
}


@pytest.fixture
def client():
    return APIClient()


def make(**overrides):
    return Listing.objects.create(**{**SAMPLE, **overrides})


# ---- bulk insert ---------------------------------------------------------
def test_bulk_insert_and_trim(client):
    payload = [{**SAMPLE, "business_name": "  Demo Cafe  ", "phone": "   "}]
    response = client.post("/api/listings/bulk", payload, format="json")
    assert response.status_code == 201
    assert response.json() == {"received": 1, "inserted": 1, "skipped_duplicates": 0}
    saved = Listing.objects.get()
    assert saved.business_name == "Demo Cafe"
    assert saved.phone is None  # blank phone -> NULL


def test_bulk_skips_duplicates_in_db_and_in_payload(client):
    make()
    payload = [
        {**SAMPLE, "business_name": "DEMO CAFE"},  # same as DB, different case
        {**SAMPLE, "business_name": "New Place"},
        {**SAMPLE, "business_name": "new place"},  # repeated inside payload
    ]
    response = client.post("/api/listings/bulk", payload, format="json")
    assert response.json() == {"received": 3, "inserted": 1, "skipped_duplicates": 2}
    assert Listing.objects.count() == 2


def test_bulk_rejects_blank_name_with_readable_message(client):
    response = client.post("/api/listings/bulk", [{**SAMPLE, "business_name": "  "}], format="json")
    assert response.status_code == 400
    assert "record 1, business_name" in response.json()["detail"]


def test_bulk_rejects_missing_field(client):
    bad = {k: v for k, v in SAMPLE.items() if k != "city"}
    response = client.post("/api/listings/bulk", [bad], format="json")
    assert response.status_code == 400
    assert "city" in response.json()["detail"]


def test_bulk_rejects_empty_and_non_list(client):
    assert client.post("/api/listings/bulk", [], format="json").status_code == 400
    assert client.post("/api/listings/bulk", SAMPLE, format="json").status_code == 400


def test_bulk_rejects_more_than_5000(client):
    response = client.post("/api/listings/bulk", [SAMPLE] * 5001, format="json")
    assert response.status_code == 413


# ---- listing endpoints ---------------------------------------------------
def test_list_is_plain_array_with_total_header(client):
    make(business_name="A")
    make(business_name="B")
    response = client.get("/api/listings")
    assert response.status_code == 200
    assert isinstance(response.json(), list) and len(response.json()) == 2
    assert response["X-Total-Count"] == "2"
    assert set(response.json()[0]) == {
        "id", "business_name", "category", "city", "address", "phone", "source", "created_at",
    }


def test_filters_search_and_pagination(client):
    make(business_name="Alpha Cafe", city="Indore", address="Palasia")
    make(business_name="Beta Clinic", city="Bhopal", category="Healthcare", address="MP Nagar")
    make(business_name="Gamma Shop", city="Indore", address="Rajwada Cafe Street")

    assert len(client.get("/api/listings", {"city": "indore"}).json()) == 2
    assert len(client.get("/api/listings", {"category": "health"}).json()) == 1
    assert len(client.get("/api/listings", {"source": "manual"}).json()) == 3
    assert len(client.get("/api/listings", {"search": "cafe"}).json()) == 2  # name OR address
    assert len(client.get("/api/listings", {"limit": 1}).json()) == 1
    assert len(client.get("/api/listings", {"limit": 1, "offset": 2}).json()) == 1
    assert client.get("/api/listings", {"search": "x" * 101}).status_code == 400


def test_get_one_and_404(client):
    listing = make()
    assert client.get(f"/api/listings/{listing.id}").json()["business_name"] == "Demo Cafe"
    assert client.get("/api/listings/9999").status_code == 404


# ---- dashboard -----------------------------------------------------------
def test_dashboard_endpoints(client):
    make(business_name="A", city="Indore")
    make(business_name="B", city="Indore", category="Healthcare")
    make(business_name="C", city="Bhopal", source="OpenStreetMap")

    assert client.get("/api/dashboard/summary").json() == {
        "total_listings": 3, "cities": 2, "categories": 2, "sources": 2,
    }
    assert client.get("/api/dashboard/city-wise").json() == [
        {"name": "Indore", "count": 2},
        {"name": "Bhopal", "count": 1},
    ]
    assert client.get("/api/dashboard/category-wise").json()[0] == {"name": "Restaurant", "count": 2}
    assert {r["name"] for r in client.get("/api/dashboard/source-wise").json()} == {"Manual Entry", "OpenStreetMap"}


def test_empty_database_dashboard(client):
    assert client.get("/api/dashboard/summary").json()["total_listings"] == 0
    assert client.get("/api/dashboard/city-wise").json() == []


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
