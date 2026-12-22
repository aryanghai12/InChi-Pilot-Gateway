from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("demand", "0002_buyerrequirement_price_unit"),
        ("registry", "0004_evidence_subject_and_product_type_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="buyerrequirement",
            name="product_type_code",
            field=models.CharField(
                blank=True,
                choices=[("CUMIN_SEEDS", "Cumin seeds"), ("BLACK_PEPPER", "Black pepper")],
                default="",
                max_length=32,
            ),
        ),
        migrations.AddConstraint(
            model_name="buyerrequirement",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("product_type_code__in", ["", "CUMIN_SEEDS", "BLACK_PEPPER"])
                ),
                name="demand_requirement_type_code_valid",
            ),
        ),
    ]
