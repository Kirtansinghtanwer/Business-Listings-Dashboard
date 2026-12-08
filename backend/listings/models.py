from django.db import models
from django.db.models.functions import Now


class Listing(models.Model):
    """One business listing (a row in the `listing_master` table)."""

    business_name = models.CharField(max_length=255, db_index=True)
    category = models.CharField(max_length=120, db_index=True)
    city = models.CharField(max_length=120, db_index=True)
    address = models.CharField(max_length=500)
    phone = models.CharField(max_length=40, null=True, blank=True)
    source = models.CharField(max_length=80, db_index=True)
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = "listing_master"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["city", "category"], name="ix_listing_city_category")
        ]

    def __str__(self):
        return f"{self.business_name} ({self.city})"
