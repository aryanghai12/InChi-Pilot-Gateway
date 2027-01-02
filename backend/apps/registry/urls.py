from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.registry.views import (
    DictionaryAttributesView,
    EvidenceItemViewSet,
    ProductViewSet,
    SupplierViewSet,
)

router = DefaultRouter()
router.register(r"suppliers", SupplierViewSet, basename="supplier")
router.register(r"products", ProductViewSet, basename="product")
router.register(r"evidence", EvidenceItemViewSet, basename="evidence")

urlpatterns = [
    path(
        "dictionary-attributes/",
        DictionaryAttributesView.as_view(),
        name="dictionary-attributes",
    ),
    path("", include(router.urls)),
]
