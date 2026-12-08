"""
API views (the endpoints). Each class below is one URL from the README table.
They are deliberately thin: the real work is in services.py.
"""

from django.db.models import Q
from rest_framework import generics, status
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Listing
from .serializers import ListingSerializer

MAX_BULK_SIZE = 5000


# Listings
class ListingPagination(LimitOffsetPagination):
    """
    ?limit=100&offset=0 (default 100, max 500) -- same as the FastAPI version.

    The React dashboard expects a plain JSON array, so we return just the list
    and put the total number of matches in the `X-Total-Count` header.
    """

    default_limit = 100
    max_limit = 500

    def get_paginated_response(self, data):
        return Response(data, headers={"X-Total-Count": str(self.count)})


class ListingListView(generics.ListAPIView):
    """GET /api/listings : list listings with optional filters and search."""

    serializer_class = ListingSerializer
    pagination_class = ListingPagination

    def get_queryset(self):
        params = self.request.query_params
        queryset = Listing.objects.all()
        for field in ("city", "category", "source"):
            value = params.get(field, "").strip()
            if value:
                queryset = queryset.filter(**{f"{field}__icontains": value})

        # ?search=cafe looks in the business name and the address
        search = params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(business_name__icontains=search) | Q(address__icontains=search)
            )
        return queryset

    def get(self, request, *args, **kwargs):
        search = request.query_params.get("search", "")
        if len(search) > 100:
            return Response(
                {"detail": "search must be 100 characters or fewer"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().get(request, *args, **kwargs)


class ListingDetailView(generics.RetrieveAPIView):
    """GET /api/listings/<id> : one listing."""

    queryset = Listing.objects.all()
    serializer_class = ListingSerializer


class BulkInsertView(APIView):
    """POST /api/listings/bulk : insert a JSON array of listings (max 5000)."""

    def post(self, request):
        data = request.data
        if not isinstance(data, list) or not data:
            return Response(
                {
                    "detail": "Request body must be a JSON array containing at least one listing"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(data) > MAX_BULK_SIZE:
            return Response(
                {
                    "detail": f"A maximum of {MAX_BULK_SIZE} listings is allowed per request"
                },
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

        serializer = ListingSerializer(data=data, many=True)
        if not serializer.is_valid():
            return Response(
                {"detail": self.describe_errors(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        inserted, skipped = services.save_new_listings(serializer.validated_data)
        result = {
            "received": len(data),
            "inserted": inserted,
            "skipped_duplicates": skipped,
        }
        return Response(result, status=status.HTTP_201_CREATED)

    @staticmethod
    def describe_errors(errors: list) -> str:
        """Turn DRF's per-record error list into one readable sentence for the UI."""
        problems = []
        for index, record_errors in enumerate(errors, start=1):
            for field, messages in record_errors.items():
                problems.append(
                    f"record {index}, {field}: {' '.join(str(m) for m in messages)}"
                )
        shown = "; ".join(problems[:5])
        extra = f" (and {len(problems) - 5} more)" if len(problems) > 5 else ""
        return f"Invalid data - {shown}{extra}"


# Dashboard
class DashboardSummaryView(APIView):
    """GET /api/dashboard/summary : the four KPI numbers."""

    def get(self, request):
        return Response(services.dashboard_summary())


class CountByView(APIView):
    """
    GET /api/dashboard/city-wise | category-wise | source-wise

    One class serves all three URLs; urls.py tells it which column to count
    via the `field` argument.
    """

    field = None

    def get(self, request):
        return Response(services.count_by(self.field))
