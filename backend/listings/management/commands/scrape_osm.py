"""
Run with:   python manage.py scrape_osm
            python manage.py scrape_osm --cities Indore Bhopal
            python manage.py scrape_osm --dry-run        (download only, do not save)

The actual scraping steps are in listings/scraper.py. This file only loops
over the cities, prints progress and saves the result into the database.
"""

import time

import requests
from django.core.management.base import BaseCommand

from listings import scraper, services
from listings.models import Listing

TARGET = 500


class Command(BaseCommand):
    help = "Collect business listings from OpenStreetMap (Overpass API) and save them to MySQL."

    def add_arguments(self, parser):
        parser.add_argument(
            "--cities",
            nargs="+",
            default=scraper.DEFAULT_CITIES,
            help="City names to collect",
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="Download and count, but do not save"
        )
        parser.add_argument(
            "--delay",
            type=float,
            default=4.0,
            help="Seconds to wait between cities (be polite)",
        )

    def handle(self, *args, **options):
        collected = []

        for number, city in enumerate(options["cities"]):
            if number > 0:
                time.sleep(options["delay"])
            try:
                city_listings = scraper.collect_city(city)
            except requests.RequestException as error:
                # One failing city should not stop the others.
                self.stderr.write(
                    self.style.WARNING(f"{city}: could not download ({error})")
                )
                continue
            self.stdout.write(f"{city}: found {len(city_listings)} listings")
            collected.extend(city_listings)

        if options["dry_run"]:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Dry run: {len(collected)} listings found, nothing saved."
                )
            )
            return

        inserted, skipped = services.save_new_listings(collected)
        total = Listing.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Saved {inserted} new listings ({skipped} duplicates skipped)."
            )
        )
        self.stdout.write(f"Database now holds {total} listings.")
        if total < TARGET:
            self.stdout.write(
                self.style.WARNING(
                    f"Fewer than {TARGET} listings. Add more cities with --cities and run again."
                )
            )
        self.stdout.write(
            "Data (c) OpenStreetMap contributors, ODbL - keep this attribution if you share it."
        )
