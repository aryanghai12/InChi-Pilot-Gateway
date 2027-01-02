import json

from django.core.serializers.json import DjangoJSONEncoder
from django.db import migrations

# Frozen copy of registry.models.VERSION_CONTENT_EXCLUDES on the day of this migration.
CONTENT_EXCLUDES = ("id", "version", "updated_at")


def _snapshot(instance):
    values = {
        field.attname: getattr(instance, field.attname)
        for field in instance._meta.concrete_fields
        if field.name not in CONTENT_EXCLUDES
    }
    return json.loads(json.dumps(values, cls=DjangoJSONEncoder))


def copy_current_versions(apps, schema_editor):
    """One row per existing supplier and product, for its current version. Older content is already lost."""
    alias = schema_editor.connection.alias
    suppliers = apps.get_model("registry", "Supplier").objects.using(alias)
    supplier_versions = apps.get_model("registry", "SupplierVersion").objects.using(
        alias
    )
    for supplier in suppliers.filter(versions__isnull=True).order_by("pk"):
        supplier_versions.create(
            supplier=supplier,
            version=supplier.version,
            content=_snapshot(supplier),
            backfilled=True,
        )

    products = apps.get_model("registry", "Product").objects.using(alias)
    product_versions = apps.get_model("registry", "ProductVersion").objects.using(alias)
    for product in products.filter(versions__isnull=True).order_by("pk"):
        product_versions.create(
            product=product,
            version=product.version,
            content=_snapshot(product),
            backfilled=True,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("registry", "0007_productversion_supplierversion_and_more"),
    ]

    operations = [
        migrations.RunPython(copy_current_versions, migrations.RunPython.noop),
    ]
