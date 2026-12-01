from django.contrib.auth.hashers import check_password, make_password
from django.core import signing
from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..models import Users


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
