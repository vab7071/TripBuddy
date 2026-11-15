from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .stats import PlatformStatsView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/stats/", PlatformStatsView.as_view(), name="platform-stats"),
    path("api/", include("users.urls")),
    path("api/", include("rides.urls")),
    path("api/", include("bookings.urls")),
    path("api/", include("reviews.urls")),
]

# Serve uploaded profile images during development only
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "TripBuddy Administration"
admin.site.site_title = "TripBuddy Admin"
admin.site.index_title = "Platform management"
