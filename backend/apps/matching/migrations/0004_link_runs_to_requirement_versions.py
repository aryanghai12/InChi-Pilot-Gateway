from django.db import migrations


def link_runs(apps, schema_editor):
    """
    Link a run only when the stored version is the content it used: same version number, and
    the requirement has not been saved since the run started. Other runs keep an empty link.
    """
    alias = schema_editor.connection.alias
    runs = apps.get_model("matching", "MatchRun").objects.using(alias)
    versions = apps.get_model("demand", "BuyerRequirementVersion").objects.using(alias)
    for version in versions.select_related("requirement").iterator():
        runs.filter(
            requirement_id=version.requirement_id,
            requirement_version=version.version,
            requirement_snapshot__isnull=True,
            started_at__gte=version.requirement.updated_at,
        ).update(requirement_snapshot=version)


class Migration(migrations.Migration):
    dependencies = [
        ("demand", "0006_backfill_requirement_versions"),
        ("matching", "0003_matchrun_requirement_snapshot"),
    ]

    operations = [
        migrations.RunPython(link_runs, migrations.RunPython.noop),
    ]
