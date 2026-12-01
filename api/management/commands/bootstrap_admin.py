import os

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from api.models import Roles, Users


DEFAULT_ROLES = (
    ("ADM", "Admin", "admin"),
    ("AUD", "Auditor", "auditor"),
    ("TECH", "Technician", "technician"),
)


def ensure_roles():
    role_map = {}
    for role_id, role_name, role_type in DEFAULT_ROLES:
        role = Roles.objects.filter(
            Q(role_name__iexact=role_name) | Q(role_type__iexact=role_type)
        ).first()
        if role is None:
            candidate = role_id
            suffix = 1
            while Roles.objects.filter(roleid=candidate).exists():
                candidate = f"{role_id}{suffix}"
                suffix += 1
            role = Roles.objects.create(roleid=candidate, role_name=role_name, role_type=role_type)
        role_map[role_name.lower()] = role
    return role_map


class Command(BaseCommand):
    help = "Create the standard roles and create or update the initial admin account from environment values."

    def handle(self, *args, **options):
        user_id = os.environ.get("WAREHOUSE_ADMIN_USER_ID", "").strip()
        username = os.environ.get("WAREHOUSE_ADMIN_USERNAME", "").strip()
        password = os.environ.get("WAREHOUSE_ADMIN_PASSWORD", "")
        if not user_id or not username or not password:
            raise CommandError(
                "Set WAREHOUSE_ADMIN_USER_ID, WAREHOUSE_ADMIN_USERNAME, and WAREHOUSE_ADMIN_PASSWORD first."
            )
        if len(password) < 8:
            raise CommandError("WAREHOUSE_ADMIN_PASSWORD must be at least 8 characters.")

        with transaction.atomic():
            roles = ensure_roles()
            conflict = Users.objects.filter(username__iexact=username).exclude(userid=user_id).exists()
            if conflict:
                raise CommandError("That username already belongs to a different user ID.")
            Users.objects.update_or_create(
                userid=user_id,
                defaults={
                    "username": username,
                    "password": make_password(password),
                    "roleid": roles["admin"],
                    "access_status": 2,
                },
            )
        self.stdout.write(self.style.SUCCESS("Default roles are ready and the admin account is enabled."))
