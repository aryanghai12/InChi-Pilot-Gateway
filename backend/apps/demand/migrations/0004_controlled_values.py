import re

from django.db import migrations, models

# Frozen copy of the approved spellings on the day of this migration (CFG-03).
UNIT_SPELLINGS = {
    "METRIC_TONNE": ("METRIC_TONNES", "METRIC_TON", "METRIC_TONS", "TONNE", "TONNES", "MT"),
    "KILOGRAM": ("KILOGRAMS", "KILOGRAMME", "KILOGRAMMES", "KG", "KGS"),
    "PIECE": ("PIECES", "PCS", "PC"),
    "LITRE": ("LITRES", "LITER", "LITERS"),
    "CARTON": ("CARTONS", "CTN", "CTNS"),
}


def approved_code(value, spellings):
    token = re.sub(r"[\s\-/&]+", "_", value.strip().upper()).strip("_")
    for code, variants in spellings.items():
        if token == code or token in variants:
            return code
    return value


def normalise_column(rows, field, spellings):
    """Spelling only. Other values stay exactly as entered, for the user to correct."""
    for value in rows.exclude(**{field: ""}).order_by().values_list(field, flat=True).distinct():
        code = approved_code(value, spellings)
        if code != value:
            rows.filter(**{field: value}).update(**{field: code})


def normalise_spellings(apps, schema_editor):
    rows = apps.get_model("demand", "BuyerRequirement").objects.using(schema_editor.connection.alias)
    for field in ("quantity_unit", "price_unit"):
        normalise_column(rows, field, UNIT_SPELLINGS)
    normalise_column(rows, "required_lead_time_unit", {"DAYS": ("DAY",)})


class Migration(migrations.Migration):

    dependencies = [
        ('demand', '0003_buyerrequirement_product_type_code'),
    ]

    operations = [
        migrations.AlterField(
            model_name='buyerrequirement',
            name='product_category',
            field=models.CharField(choices=[('AGRICULTURE_FOOD', 'Agriculture & Food'), ('MINERALS_METALS', 'Minerals & Metals'), ('MARINE_PRODUCTS', 'Marine Products'), ('CHEMICALS', 'Chemicals'), ('PETROLEUM_PRODUCTS', 'Petroleum Products'), ('Agriculture and Food', 'Agriculture and Food'), ('Textiles', 'Textiles'), ('Engineering Goods', 'Engineering Goods'), ('Electronic Goods', 'Electronic Goods'), ('Chemicals', 'Chemicals'), ('Minerals & Metals', 'Minerals & Metals'), ('Marine Products', 'Marine Products')], db_index=True, max_length=100),
        ),
        migrations.AlterField(
            model_name='buyerrequirement',
            name='required_lead_time_unit',
            field=models.CharField(blank=True, default='DAYS', max_length=30),
        ),
        # The old spelling is not recorded, so reversing leaves the approved code in place.
        migrations.RunPython(normalise_spellings, migrations.RunPython.noop),
    ]
