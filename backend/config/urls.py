"""Top-level URL map: admin and the listings API under /api/."""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def root(request):
    return JsonResponse({"message": "Business Listings API is running"})


def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("", root),
    path("health", health),
    path("admin/", admin.site.urls),
    # All real endpoints: /api/listings, /api/dashboard/...
    path("api/", include("listings.urls")),
]
