from uuid import uuid4

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..models import Roles, Users


@api_view(['POST'])
def register(request):
    username = str(request.data.get("username", "")).strip()
    password = request.data.get("password", "")
    role_type = str(request.data.get("role_type", "")).strip().lower()

    if not username or not isinstance(password, str) or not password:
        return Response({"message": "Name and password are required"}, status=status.HTTP_400_BAD_REQUEST)
    if role_type not in {"technician", "auditor"}:
        return Response({"message": "Choose a valid role type"}, status=status.HTTP_400_BAD_REQUEST)

    role_aliases = {"technician": ("technician", "tech"), "auditor": ("auditor", "audit")}[role_type]
    role_name = "Technician" if role_type == "technician" else "Auditor"
    role_id_prefix = "TECH" if role_type == "technician" else "AUD"

    try:
        validate_password(password)
    except ValidationError as error:
        return Response({"message": " ".join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        # Serialize registration so missing role rows and duplicate names are
        # handled safely when requests arrive at the same time.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [731942003])

        role_query = Q()
        for alias in role_aliases:
            role_query |= Q(role_type__iexact=alias) | Q(role_name__iexact=alias)
        role = Roles.objects.filter(role_query).first()

        if role is None:
            role_id = role_id_prefix
            suffix = 1
            while Roles.objects.filter(roleid=role_id).exists():
                role_id = f"{role_id_prefix}{suffix}"
                suffix += 1
            role = Roles.objects.create(
                roleid=role_id,
                role_name=role_name,
                role_type=role_type,
            )

        role_values = {(role.role_name or "").strip().lower(), (role.role_type or "").strip().lower()}
        if role_values & {"admin", "administrator"}:
            return Response({"message": "Admin accounts can only be created by an administrator"}, status=status.HTTP_400_BAD_REQUEST)

        if Users.objects.filter(username__iexact=username).exists():
            return Response({"message": "That name is already registered"}, status=status.HTTP_409_CONFLICT)

        user = Users.objects.create(
            userid=uuid4().hex.upper(),
            username=username,
            password=make_password(password),
            roleid=role,
            access_status=1 if role_type == "auditor" else 0,
        )

    return Response({
        "message": "Account created. You can now sign in.",
        "user_id": user.userid,
        "username": user.username,
        "role_type": role.role_type,
        "role_name": role.role_name,
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def login(request):
    login_id = request.data.get("username", request.data.get("user_id", "")).strip()
    password = request.data.get("password", "")
    if not login_id or not password:
        return Response({"message": "Username or user ID and password are required"}, status=status.HTTP_400_BAD_REQUEST)

    # Accept either username or the unique user ID, then fetch the role in the
    # same query. Credentials stay in the POST body and are never returned.
    user = Users.objects.select_related('roleid').filter(
        Q(username__iexact=login_id) | Q(userid__iexact=login_id),
    ).first()
    if user is None:
        return Response({"message": "Invalid username or password"}, status=status.HTTP_401_UNAUTHORIZED)

    if not check_password(password, user.password):
        # Support existing plain-text records once, then upgrade them to a hash.
        if user.password != password:
            return Response({"message": "Invalid username or password"}, status=status.HTTP_401_UNAUTHORIZED)
        user.password = make_password(password)
        user.save(update_fields=["password"])

    token = signing.dumps({"user_id": user.userid}, salt="warehouse-login")
    return Response({
        "token": token,
        "user": {
            "user_id": user.userid,
            "username": user.username,
            "role_id": user.roleid_id,
            "role_type": user.roleid.role_type,
            "role_name": user.roleid.role_name,
        }
    })