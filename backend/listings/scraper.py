"""
Data collection (the "scraper") - Part 1 of the assessment.

Read this file top to bottom, it is one simple story in four steps:

    STEP 1  build_query()          Write the question we want to ask the directory
    STEP 2  download_elements()    Send the question over the internet, get JSON back
    STEP 3  clean_element()        Turn one raw item into one tidy listing dict
    STEP 4  (services.py)          Save the tidy listings in MySQL, skipping duplicates

`collect_city()` below runs steps 1 -> 2 -> 3 for one city.
The command `python manage.py scrape_osm` runs it for many cities and then does step 4.

Which directory do we collect from?
    OpenStreetMap, a public business/place directory, through its open Overpass API.
    It returns clean structured data (no fragile HTML parsing, no login or
    captcha), so the scraper stays short and easy to understand.
    Please keep to the polite settings below (one request per city, then a pause).
"""

import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
SOURCE_NAME = "OpenStreetMap"
STATE = "Madhya Pradesh"
DEFAULT_CITIES = ["Indore", "Bhopal", "Ujjain", "Dewas", "Gwalior", "Jabalpur"]
REQUEST_TIMEOUT_SECONDS = 90
USER_AGENT = "BusinessDashboard/2.0 (educational project)"


# STEP 1: write the question
def build_query(city: str) -> str:
    """
    Overpass has its own small query language. In plain English this says:

        "Inside the administrative area called <city>, give me every node/way
         that has a name AND is a shop or an amenity (cafe, bank, hospital ...)."
    """
    return f"""
    [out:json][timeout:60];
    area["name"="{city}"]["boundary"="administrative"]->.searchArea;
    (
      node["name"]["shop"](area.searchArea);
      way["name"]["shop"](area.searchArea);
      node["name"]["amenity"](area.searchArea);
      way["name"]["amenity"](area.searchArea);
    );
    out center tags;
    """


# STEP 2: send the question, get the raw answer
def download_elements(city: str) -> list[dict]:
    """
    Ask the directory and return the raw list of "elements".

    One element looks like this (shortened):
        {"type": "node", "id": 123,
         "tags": {"name": "Cafe Moka", "amenity": "cafe", "addr:street": "MG Road", "phone": "+91 ..."}}
    """
    response = requests.post(
        OVERPASS_URL,
        data={"data": build_query(city)},
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json().get("elements", [])


# STEP 3: clean one raw element
def pretty_category(raw_tag: str) -> str:
    """'fast_food' -> 'Fast Food'"""
    return raw_tag.replace("_", " ").title()


def clean_element(element: dict, city: str) -> dict | None:
    """
    Convert one raw element into a dict that matches the Listing model.
    Returns None if the element is unusable (for example it has no name).
    """
    tags = element.get("tags", {})

    name = (tags.get("name") or "").strip()
    if not name:
        return None

    raw_category = tags.get("shop") or tags.get("amenity") or "other"

    address_parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:suburb"),
        city,
        STATE,
    ]
    address = ", ".join(part for part in address_parts if part)

    phone = tags.get("phone") or tags.get("contact:phone")

    return {
        "business_name": name[:255],
        "category": pretty_category(str(raw_category))[:120],
        "city": city,
        "address": address[:500],
        "phone": phone[:40] if phone else None,
        "source": SOURCE_NAME,
    }


def collect_city(city: str) -> list[dict]:
    """Download one city and return a list of clean listing dicts."""
    listings = []
    for element in download_elements(city):
        listing = clean_element(element, city)
        if listing is not None:
            listings.append(listing)
    return listings
