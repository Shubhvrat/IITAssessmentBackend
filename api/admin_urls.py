from django.urls import path
from .views.admin import list_roles, update_user, users

urlpatterns = [
    path('roles/', list_roles, name='admin-roles'),
    path('users/', users, name='admin-users'),
    path('users/<str:user_id>/', update_user, name='admin-update-user'),
]
