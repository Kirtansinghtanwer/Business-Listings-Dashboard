"""Scraper tests run offline: the internet call is replaced with fake data."""
import pytest
import requests
from django.core.management import call_command

from listings import scraper
from listings.models import Listing

FAKE_ELEMENTS = [
    {  # complete record
        "type": "node",
        "tags": {
            "name": "Cafe Moka", "amenity": "fast_food", "addr:housenumber": "12",
            "addr:street": "MG Road", "addr:suburb": "Palasia", "phone": "+91 731 000000",
        },
    },
    {  # shop beats amenity, phone via contact:phone, no address parts
        "type": "way",
        "tags": {"name": "City Mart", "shop": "supermarket", "amenity": "marketplace", "contact:phone": "123"},
    },
    {"type": "node", "tags": {"amenity": "bench"}},  # no name -> skipped
    {"type": "node", "tags": {"name": "  ", "shop": "kiosk"}},  # blank name -> skipped
    {"type": "node", "tags": {"name": "Mystery Place"}},  # no category -> Other
]


def test_clean_element_complete():
    assert scraper.clean_element(FAKE_ELEMENTS[0], "Indore") == {
        "business_name": "Cafe Moka",
        "category": "Fast Food",
        "city": "Indore",
        "address": "12, MG Road, Palasia, Indore, Madhya Pradesh",
        "phone": "+91 731 000000",
        "source": "OpenStreetMap",
    }


def test_clean_element_shop_wins_and_contact_phone():
    listing = scraper.clean_element(FAKE_ELEMENTS[1], "Bhopal")
    assert listing["category"] == "Supermarket"
    assert listing["phone"] == "123"
    assert listing["address"] == "Bhopal, Madhya Pradesh"


def test_clean_element_skips_nameless_and_defaults_category():
    assert scraper.clean_element(FAKE_ELEMENTS[2], "Indore") is None
    assert scraper.clean_element(FAKE_ELEMENTS[3], "Indore") is None
    assert scraper.clean_element(FAKE_ELEMENTS[4], "Indore")["category"] == "Other"


def test_query_mentions_the_city():
    assert '"name"="Ujjain"' in scraper.build_query("Ujjain")


@pytest.mark.django_db
def test_scrape_command_saves_and_skips_duplicates(monkeypatch):
    monkeypatch.setattr(scraper, "download_elements", lambda city: FAKE_ELEMENTS)
    call_command("scrape_osm", "--cities", "Indore", "--delay", "0")
    assert Listing.objects.count() == 3
    call_command("scrape_osm", "--cities", "Indore", "--delay", "0")  # run again
    assert Listing.objects.count() == 3  # nothing duplicated


@pytest.mark.django_db
def test_scrape_dry_run_saves_nothing(monkeypatch):
    monkeypatch.setattr(scraper, "download_elements", lambda city: FAKE_ELEMENTS)
    call_command("scrape_osm", "--cities", "Indore", "--dry-run")
    assert Listing.objects.count() == 0


@pytest.mark.django_db
def test_scrape_command_survives_download_error(monkeypatch):
    def boom(city):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(scraper, "download_elements", boom)
    call_command("scrape_osm", "--cities", "Indore", "--delay", "0")  # must not raise
    assert Listing.objects.count() == 0
