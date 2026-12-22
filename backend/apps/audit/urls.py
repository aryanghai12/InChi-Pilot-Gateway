from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.audit.views import AuditEventViewSet

# SimpleRouter: no extra API root view or format-suffix routes for a read-only resource.
router = SimpleRouter()
router.register(r"audit/events", AuditEventViewSet, basename="audit-event")

urlpatterns = [
    path("", include(router.urls)),
]
