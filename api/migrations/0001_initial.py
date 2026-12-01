# Generated migration corrected to create the API tables in PostgreSQL.
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Locations',
            fields=[
                ('location', models.TextField(db_column='Location', primary_key=True, serialize=False)),
                ('status', models.TextField(db_column='Status')),
            ],
            options={'db_table': 'Locations', 'managed': True},
        ),
        migrations.CreateModel(
            name='Pallets',
            fields=[
                ('pallet_number', models.AutoField(db_column='Pallet_Number', primary_key=True, serialize=False)),
                ('barcode', models.TextField(db_column='Barcode')),
                ('item_name', models.TextField(db_column='Item_Name')),
                ('quantity', models.IntegerField(db_column='Quantity')),
                ('location', models.TextField(db_column='Location')),
            ],
            options={'db_table': 'Pallets', 'managed': True},
        ),
        migrations.CreateModel(
            name='Roles',
            fields=[
                ('roleid', models.TextField(db_column='RoleId', primary_key=True, serialize=False)),
                ('role_type', models.TextField(db_column='Role_Type')),
                ('role_name', models.TextField(db_column='Role_Name')),
            ],
            options={'db_table': 'Roles', 'managed': True},
        ),
        migrations.CreateModel(
            name='Users',
            fields=[
                ('userid', models.TextField(db_column='UserID', primary_key=True, serialize=False)),
                ('username', models.TextField(db_column='UserName')),
                ('password', models.TextField(db_column='Password')),
                ('access_status', models.IntegerField(db_column='Access_Status')),
                ('roleid', models.ForeignKey(db_column='RoleId', on_delete=django.db.models.deletion.DO_NOTHING, to='api.roles')),
            ],
            options={'db_table': 'Users', 'managed': True},
        ),
        migrations.CreateModel(
            name='History',
            fields=[
                ('srno', models.IntegerField(db_column='SrNo', primary_key=True, serialize=False)),
                ('location', models.TextField(db_column='Location')),
                ('time_in', models.IntegerField(db_column='Time_In')),
                ('time_out', models.IntegerField(db_column='Time_Out')),
                ('pallet_number', models.ForeignKey(db_column='Pallet_Number', on_delete=django.db.models.deletion.DO_NOTHING, to='api.pallets')),
            ],
            options={'db_table': 'History', 'managed': True},
        ),
    ]
