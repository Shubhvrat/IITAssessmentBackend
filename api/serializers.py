from rest_framework import serializers
from .models import Pallets
from .models import Locations
from .models import Users

class PalletsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pallets
        fields = '__all__'


class LocationsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Locations
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = Users
        fields = ['userid', 'username', 'roleid', 'access_status']

