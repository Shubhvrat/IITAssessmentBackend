from django.db import migrations


def seed_warehouse_locations(apps, schema_editor):
    Locations = apps.get_model("api", "Locations")
    locations = Locations.objects.using(schema_editor.connection.alias)

    # A1 is the entry point; the grid has 24 storage slots from B1 through E5.
    for index in range(1, 25):
        location = f"{chr(65 + index % 5)}{index // 5 + 1}"
        locations.get_or_create(location=location, defaults={"status": "0"})


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0002_alter_history_options_alter_locations_options_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_warehouse_locations, migrations.RunPython.noop),
    ]