from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login, name='login'),
    path('register/', views.register, name='register'),
    path('products/', views.getProducts),
    path('createPallet/', views.create_pallet, name='create-pallet'),
    path('pallets/<str:location_value>/', views.remove_pallet, name='remove-pallet'),
    path('reserveLocation/', views.reserve_location, name='reserve-location'),
    path('releaseLocation/', views.release_location, name='release-location'),
    path('locationStatus/', views.getLocationStatus),
    path('warehouseSnapshot/', views.get_warehouse_snapshot, name='warehouse-snapshot'),
]
