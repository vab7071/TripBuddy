from rest_framework.routers import SimpleRouter

from .views import RideViewSet

router = SimpleRouter()
router.register("rides", RideViewSet, basename="ride")

urlpatterns = router.urls
