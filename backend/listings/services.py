"""
Business logic lives here (not in views), so the API and the scraper
share the same logic.
"""
from django.db.models import Count, F

from .models import Listing


def duplicate_key(business_name: str, city: str, address: str) -> tuple[str, str, str]:
    """
    Two listings are "the same business" when name + city + address match,
    ignoring upper/lower case. This tuple is that identity.
    """
    return (business_name.casefold(), city.casefold(), address.casefold())


def save_new_listings(records: list[dict]) -> tuple[int, int]:
    """
    Save a list of listing dicts, skipping duplicates.

    Duplicates are skipped if they already exist in the database OR appear
    twice inside `records`. Returns (inserted_count, skipped_count).
    """
    if not records:
        return 0, 0

    # 1. Which listings are already stored? (only look at cities we are inserting)
    cities = {record["city"] for record in records}
    existing_rows = Listing.objects.filter(city__in=cities).values_list("business_name", "city", "address")
    seen = {duplicate_key(*row) for row in existing_rows}

    # 2. Keep only the records we have not seen yet.
    new_listings = []
    for record in records:
        key = duplicate_key(record["business_name"], record["city"], record["address"])
        if key in seen:
            continue
        seen.add(key)  # also catches duplicates inside the same batch
        new_listings.append(Listing(**record))

    # 3. One bulk INSERT for everything new.
    Listing.objects.bulk_create(new_listings, batch_size=500)
    return len(new_listings), len(records) - len(new_listings)


def count_by(field_name: str) -> list[dict]:
    """
    Count listings per value of `field_name` (e.g. 'city'), biggest first.
    Returns [{"name": "Indore", "count": 120}, ...] for the dashboard charts.
    """
    return list(
        Listing.objects.values(name=F(field_name))
        .annotate(count=Count("id"))
        .order_by("-count", "name")
    )


def dashboard_summary() -> dict:
    """The four numbers shown in the KPI cards at the top of the dashboard."""
    qs = Listing.objects
    return {
        "total_listings": qs.count(),
        "cities": qs.values("city").distinct().count(),
        "categories": qs.values("category").distinct().count(),
        "sources": qs.values("source").distinct().count(),
    }
