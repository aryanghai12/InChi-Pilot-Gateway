from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.matching.views import MatchRunViewSet

# SimpleRouter: no extra API root view or format-suffix routes.
router = SimpleRouter()
router.register(r"matching/runs", MatchRunViewSet, basename="match-run")

urlpatterns = [
    path("", include(router.urls)),
]
