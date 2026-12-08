"""
Serializers turn model objects into JSON (and validate incoming JSON).
They replace the Pydantic schemas from the FastAPI version.
"""

from rest_framework import serializers

from .models import Listing


class ListingSerializer(serializers.ModelSerializer):
    """Used both to validate bulk-import records and to show listings."""

    phone = serializers.CharField(
        max_length=40, required=False, allow_null=True, allow_blank=True
    )

    class Meta:
        model = Listing
        fields = [
            "id",
            "business_name",
            "category",
            "city",
            "address",
            "phone",
            "source",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_phone(self, value):
        value = (value or "").strip()
        return value or None
