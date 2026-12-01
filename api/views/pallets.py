from django.db import connection, transaction
from django.db.models import Max
from django.utils import timezone
from django.forms.models import model_to_dict
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..models import History, Locations, Pallets
from ..permissions import roles_required, warehouse_operator_required
from ..serializers import PalletsSerializer


def next_history_id():
    # Called inside transaction.atomic() so concurrent writers share one lock.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [731942001])
    return (History.objects.aggregate(max_srno=Max("srno"))["max_srno"] or 0) + 1

@api_view(['GET'])
@roles_required("admin", "auditor", "technician")
def getProducts(request):
    location_value = request.GET.get("location")
    pallet = Pallets.objects.filter(location=location_value).first()
    if pallet is None:
        return Response({"message": "No pallet found for this location"}, status=status.HTTP_404_NOT_FOUND)
    return Response({"message": "Pallet details fetched successfully", "data": model_to_dict(pallet)})

@api_view(['POST'])
@warehouse_operator_required
def create_pallet(request):
    serializer = PalletsSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    location_value = serializer.validated_data['location']
    with transaction.atomic():
        # Atomically claim the reservation so concurrent submissions cannot
        # both create a pallet in the same location.
        changed = Locations.objects.filter(location=location_value, status='2').update(status='1')
        if changed != 1:
            location = Locations.objects.filter(location=location_value).first()
            if location is None:
                return Response({"message": "Location not found"}, status=status.HTTP_404_NOT_FOUND)
            return Response({"message": "Location must be reserved before creating a pallet", "status": int(location.status)}, status=status.HTTP_409_CONFLICT)

        pallet = serializer.save()

        # SrNo is a table-wide primary key. Serialize this short insert section
        # to prevent duplicate IDs when different locations fill concurrently.
        next_srno = next_history_id()
        History.objects.create(
            srno=next_srno,
            pallet_number_id=pallet.pallet_number,
            location=location_value,
            time_in=int(timezone.now().timestamp()),
            time_out=0,
        )

    return Response(PalletsSerializer(pallet).data, status=status.HTTP_201_CREATED)

@api_view(['DELETE'])
@warehouse_operator_required
def remove_pallet(request, location_value):

    with transaction.atomic():
        pallet = Pallets.objects.filter(location=location_value).first()
        if pallet is None:
            return Response({"message": "No pallet found for this location"}, status=status.HTTP_404_NOT_FOUND)

        changed = Locations.objects.filter(location=location_value, status='1').update(status='0')
        if changed != 1:
            location = Locations.objects.filter(location=location_value).first()
            current_status = int(location.status) if location else None
            return Response({"message": "Location is not full", "status": current_status}, status=status.HTTP_409_CONFLICT)

        unloaded_at = int(timezone.now().timestamp())
        pallet.location = "A1"
        pallet.save(update_fields=["location"])
        closed = History.objects.filter(pallet_number_id=pallet.pallet_number, time_out=0).update(time_out=unloaded_at)
        if closed == 0:
            next_srno = next_history_id()
            History.objects.create(
                srno=next_srno,
                pallet_number_id=pallet.pallet_number,
                location=location_value,
                time_in=unloaded_at,
                time_out=unloaded_at,
            )

    return Response({"location": location_value, "status": 0, "message": "Pallet unloaded to A1"})
