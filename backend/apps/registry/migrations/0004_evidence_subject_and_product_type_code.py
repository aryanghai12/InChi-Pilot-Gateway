from django.db import migrations, models


def populate_evidence_subjects(apps, schema_editor):
    EvidenceItem = apps.get_model("registry", "EvidenceItem")
    evidence = EvidenceItem.objects.using(schema_editor.connection.alias)

    invalid_rows = evidence.filter(
        models.Q(supplier__isnull=True, product__isnull=True)
        | models.Q(supplier__isnull=False, product__isnull=False)
    )
    if invalid_rows.exists():
        raise RuntimeError(
            "Cannot migrate evidence subjects: every evidence row must have exactly "
            "one supplier or product parent."
        )

    evidence.filter(supplier__isnull=False).update(
        subject_type="supplier",
        subject_id=models.F("supplier_id"),
    )
    evidence.filter(product__isnull=False).update(
        subject_type="product",
        subject_id=models.F("product_id"),
    )


class Migration(migrations.Migration):

    dependencies = [
        ("registry", "0003_confirmedevidencefailure_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="product_type_code",
            field=models.CharField(
                blank=True,
                choices=[("CUMIN_SEEDS", "Cumin seeds"), ("BLACK_PEPPER", "Black pepper")],
                default="",
                max_length=32,
            ),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("product_type_code__in", ["", "CUMIN_SEEDS", "BLACK_PEPPER"])
                ),
                name="registry_product_type_code_valid",
            ),
        ),
        migrations.AddField(
            model_name="evidenceitem",
            name="subject_type",
            field=models.CharField(
                choices=[("supplier", "Supplier"), ("product", "Product")],
                max_length=20,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="evidenceitem",
            name="subject_id",
            field=models.UUIDField(null=True),
        ),
        migrations.RunPython(
            populate_evidence_subjects,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="evidenceitem",
            name="subject_type",
            field=models.CharField(
                choices=[("supplier", "Supplier"), ("product", "Product")],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="evidenceitem",
            name="subject_id",
            field=models.UUIDField(),
        ),
        migrations.AddConstraint(
            model_name="evidenceitem",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("subject_type__in", ["supplier", "product"])
                ),
                name="registry_evidence_subject_type_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="evidenceitem",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(
                        subject_type="supplier",
                        subject_id=models.F("supplier_id"),
                        product__isnull=True,
                    )
                    | models.Q(
                        subject_type="product",
                        subject_id=models.F("product_id"),
                        supplier__isnull=True,
                    )
                ),
                name="registry_evidence_subject_matches_parent",
            ),
        ),
    ]
