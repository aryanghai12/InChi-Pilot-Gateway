"""View mixin that commits a material change and its audit event together (ISSUE-006)."""

from django.db import transaction


class AtomicMutationMixin:
    """
    Run DRF create, update (PUT and PATCH) and destroy inside one ``transaction.atomic()``.

    ``perform_create`` / ``perform_update`` save the record and call
    ``audit.services.record_event()``, which raises inside a transaction. A failed audit
    insert therefore rolls the change back instead of leaving an unaudited write
    (ARCHITECTURE.md §5, AGENTS.md §B rule 11). Custom workflow actions wrap their own
    save and audit call in ``transaction.atomic()``.
    """

    def create(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().destroy(request, *args, **kwargs)
