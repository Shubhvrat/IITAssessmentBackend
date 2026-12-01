from django.urls import path
from .views.audit import audit_dashboard

urlpatterns = [
    path('dashboard/', audit_dashboard, name='audit-dashboard'),
]
