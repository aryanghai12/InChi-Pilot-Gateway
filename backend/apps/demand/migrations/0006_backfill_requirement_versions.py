import json

from django.core.serializers.json import DjangoJSONEncoder
from django.db import migrations

# Frozen copy of demand.models.VERSION_CONTENT_EXCLUDES on the day of this migration.
CONTENT_EXCLUDES = ("id", "version", "updated_at")


def copy_current_versions(apps, schema_editor):
    """One row per existing requirement, for its current version. Older content is already lost."""
    alias = schema_editor.connection.alias
    requirements = apps.get_model("demand", "BuyerRequirement").objects.using(alias)
    versions = apps.get_model("demand", "BuyerRequirementVersion").objects.using(alias)
    for requirement in requirements.filter(versions__isnull=True).order_by("pk"):
        values = {
            field.attname: getattr(requirement, field.attname)
            for field in requirement._meta.concrete_fields
            if field.name not in CONTENT_EXCLUDES
        }
        versions.create(
            requirement=requirement,
            version=requirement.version,
            content=json.loads(json.dumps(values, cls=DjangoJSONEncoder)),
            backfilled=True,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("demand", "0005_buyerrequirementversion"),
    ]

    operations = [
        migrations.RunPython(copy_current_versions, migrations.RunPython.noop),
    ]
