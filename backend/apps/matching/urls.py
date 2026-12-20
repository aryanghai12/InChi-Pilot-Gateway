from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.matching.views import MatchDispositionViewSet, MatchRunViewSet

# SimpleRouter: no extra API root view or format-suffix routes.
router = SimpleRouter()
router.register(r"matching/runs", MatchRunViewSet, basename="match-run")
# M7 (DEP-04). Mounted under matching/ only: /api/v1/dispositions/ stays a JSON 404.
router.register(
    r"matching/dispositions", MatchDispositionViewSet, basename="match-disposition"
)

urlpatterns = [
    path("", include(router.urls)),
]
