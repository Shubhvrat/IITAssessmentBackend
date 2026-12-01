from django.db import models

class History(models.Model):
    srno = models.IntegerField(db_column='SrNo', primary_key=True)  # Field name made lowercase.
    pallet_number = models.ForeignKey('Pallets', models.DO_NOTHING, db_column='Pallet_Number')  # Field name made lowercase.
    location = models.TextField(db_column='Location')  # Field name made lowercase.
    time_in = models.IntegerField(db_column='Time_In')  # Field name made lowercase.
    time_out = models.IntegerField(db_column='Time_Out')  # Field name made lowercase.

    class Meta:
        managed = True
        db_table = 'History'


class Locations(models.Model):
    location = models.TextField(db_column='Location', primary_key=True)  # Field name made lowercase.
    status = models.TextField(db_column='Status')  # Field name made lowercase.

    class Meta:
        managed = True
        db_table = 'Locations'


class Pallets(models.Model):
    pallet_number = models.AutoField(db_column='Pallet_Number', primary_key=True)  # Field name made lowercase.
    barcode = models.TextField(db_column='Barcode')  # Field name made lowercase.
    item_name = models.TextField(db_column='Item_Name')  # Field name made lowercase.
    quantity = models.IntegerField(db_column='Quantity')  # Field name made lowercase.
    location = models.TextField(db_column='Location')  # Field name made lowercase.

    class Meta:
        managed = True
        db_table = 'Pallets'


class Roles(models.Model):
    roleid = models.TextField(db_column='RoleId', primary_key=True)  # Field name made lowercase.
    role_type = models.TextField(db_column='Role_Type')  # Field name made lowercase.
    role_name = models.TextField(db_column='Role_Name')  # Field name made lowercase.

    class Meta:
        managed = True
        db_table = 'Roles'


class Users(models.Model):
    userid = models.TextField(db_column='UserID', primary_key=True)  # Field name made lowercase.
    username = models.TextField(db_column='UserName')  # Field name made lowercase.
    password = models.TextField(db_column='Password')  # Field name made lowercase.
    roleid = models.ForeignKey(Roles, models.DO_NOTHING, db_column='RoleId')  # Field name made lowercase.
    access_status = models.IntegerField(db_column='Access_Status')  # Field name made lowercase.

    class Meta:
        managed = True
        db_table = 'Users'

