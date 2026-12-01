from functools import wraps

from django.core import signing
from rest_framework.response import Response

from .models import Users


def role_key(user):
    values = (user.roleid.role_name, user.roleid.role_type)
    for value in values:
        normalized = (value or "").strip().lower()
        if normalized in {"admin", "administrator"}:
            return "admin"
        if normalized in {"audit", "auditor"}:
            return "auditor"
        if normalized in {"technician", "tech"}:
            return "technician"
    return ""


def roles_required(*allowed_roles):
    def decorate(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            def not_found():
                return Response({"detail": "Not found."}, status=404)

            auth_header = request.headers.get("Authorization", "")
            scheme, _, token = auth_header.partition(" ")
            if scheme.lower() != "bearer" or not token:
                return not_found()

            try:
                token_data = signing.loads(token, salt="warehouse-login", max_age=8 * 60 * 60)
            except signing.BadSignature:
                return not_found()

            user = Users.objects.select_related("roleid").filter(
                userid=token_data.get("user_id"),
            ).first()
            if user is None or role_key(user) not in allowed_roles:
                return not_found()

            request.warehouse_user = user
            request.warehouse_role = role_key(user)
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorate


warehouse_operator_required = roles_required("admin", "technician")
admin_required = roles_required("admin")
