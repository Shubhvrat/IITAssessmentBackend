from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..models import Roles, Users
from ..permissions import admin_required


def access_code_for_role(role):
    role_values = {(role.role_name or "").strip().lower(), (role.role_type or "").strip().lower()}
    if role_values & {"admin", "administrator"}:
        return 2
    if role_values & {"audit", "auditor"}:
        return 1
    return 0


def serialize_user(user):
    return {
        "user_id": user.userid,
        "username": user.username,
        "role_id": user.roleid_id,
        "role_name": user.roleid.role_name,
        "role_type": user.roleid.role_type,
        "access_status": user.access_status,
    }


@api_view(["GET"])
@admin_required
def list_roles(request):
    roles = Roles.objects.order_by("role_name")
    return Response([{
        "role_id": role.roleid,
        "role_name": role.role_name,
        "role_type": role.role_type,
    } for role in roles])


@api_view(["GET", "POST"])
@admin_required
def users(request):
    if request.method == "GET":
        users_query = Users.objects.select_related("roleid").order_by("username")
        return Response([serialize_user(user) for user in users_query])

    user_id = str(request.data.get("user_id", "")).strip()
    username = str(request.data.get("username", "")).strip()
    password = request.data.get("password", "")
    role_id = str(request.data.get("role_id", "")).strip()
    if not all((user_id, username, password, role_id)):
        return Response({"message": "user_id, username, password, and role_id are required"}, status=status.HTTP_400_BAD_REQUEST)
    if Users.objects.filter(userid=user_id).exists() or Users.objects.filter(username__iexact=username).exists():
        return Response({"message": "User ID or username already exists"}, status=status.HTTP_409_CONFLICT)

    role = Roles.objects.filter(roleid=role_id).first()
    if role is None:
        return Response({"message": "Role not found"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_password(password)
    except ValidationError as error:
        return Response({"message": " ".join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        user = Users.objects.create(
            userid=user_id,
            username=username,
            password=make_password(password),
            roleid=role,
            access_status=access_code_for_role(role),
        )
    return Response(serialize_user(user), status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@admin_required
def update_user(request, user_id):
    if request.method == "DELETE":
        if user_id == request.warehouse_user.userid:
            return Response({"message": "You cannot remove your own account"}, status=status.HTTP_409_CONFLICT)
        deleted, _ = Users.objects.filter(userid=user_id).delete()
        if not deleted:
            return Response({"detail": "Not found."}, status=404)
        return Response(status=status.HTTP_204_NO_CONTENT)
    with transaction.atomic():
        user = Users.objects.select_related("roleid").filter(userid=user_id).first()
        if user is None:
            return Response({"detail": "Not found."}, status=404)

        changed = False
        role_id = request.data.get("role_id")
        if role_id is not None:
            role = Roles.objects.filter(roleid=str(role_id)).first()
            if role is None:
                return Response({"message": "Role not found"}, status=status.HTTP_400_BAD_REQUEST)
            if user.userid == request.warehouse_user.userid and role.roleid != user.roleid_id:
                return Response({"message": "You cannot change your own role"}, status=status.HTTP_409_CONFLICT)
            user.roleid = role
            user.access_status = access_code_for_role(role)
            changed = True

        if "password" in request.data:
            password = request.data.get("password", "")
            if not password:
                return Response({"message": "Password cannot be empty"}, status=status.HTTP_400_BAD_REQUEST)
            try:
                validate_password(password, user=user)
            except ValidationError as error:
                return Response({"message": " ".join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)
            user.password = make_password(password)
            changed = True

        if not changed:
            return Response({"message": "Provide role_id or password"}, status=status.HTTP_400_BAD_REQUEST)

        user.save(update_fields=["roleid", "password", "access_status"])
        user.refresh_from_db()
    return Response(serialize_user(user))
