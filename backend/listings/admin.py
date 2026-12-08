from django.contrib import admin

from .models import Listing


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    """Browse/search/edit listings at /admin/ (create a user with `createsuperuser`)."""

    list_display = ("business_name", "category", "city", "phone", "source", "created_at")
    list_filter = ("city", "category", "source")
    search_fields = ("business_name", "address")
