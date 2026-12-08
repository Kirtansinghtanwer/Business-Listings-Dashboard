"""
All API URLs (mounted under /api/ by config/urls.py).

No trailing slashes, so the existing React frontend works unchanged.
"""
from django.urls import path

from . import views

urlpatterns = [
    path("listings", views.ListingListView.as_view()),
    path("listings/bulk", views.BulkInsertView.as_view()),
    path("listings/<int:pk>", views.ListingDetailView.as_view()),
    path("dashboard/summary", views.DashboardSummaryView.as_view()),
    path("dashboard/city-wise", views.CountByView.as_view(field="city")),
    path("dashboard/category-wise", views.CountByView.as_view(field="category")),
    path("dashboard/source-wise", views.CountByView.as_view(field="source")),
]
