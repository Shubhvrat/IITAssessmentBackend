from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..models import Locations, Pallets
from ..permissions import roles_required, warehouse_operator_required

@api_view(['POST'])
@warehouse_operator_required
def reserve_location(request):
    location_value = request.data.get("location")
    if not location_value:
        return Response({"message": "location is required"}, status=status.HTTP_400_BAD_REQUEST)


    changed = Locations.objects.filter(location=location_value, status='0').update(status='2')
    if changed == 1:
        return Response({"location": location_value, "status": 2, "message": "Location reserved"})

    location = Locations.objects.filter(location=location_value).first()
    if location is None:
        return Response({"message": "Location not found"}, status=status.HTTP_404_NOT_FOUND)
    return Response({"message": "Location is not empty", "status": int(location.status)}, status=status.HTTP_409_CONFLICT)


@api_view(['POST'])
@warehouse_operator_required
def release_location(request):
    location_value = request.data.get("location")
    if not location_value:
        return Response({"message": "location is required"}, status=status.HTTP_400_BAD_REQUEST)

    changed = Locations.objects.filter(location=location_value, status='2').update(status='0')
    if changed == 1:
        return Response({"location": location_value, "status": 0, "message": "Reservation released"})
    location = Locations.objects.filter(location=location_value).first()
    if location is None:
        return Response({"message": "Location not found"}, status=status.HTTP_404_NOT_FOUND)
    return Response({"message": "Location is not reserved", "status": int(location.status)}, status=status.HTTP_409_CONFLICT)

@api_view(['GET'])
@roles_required("admin", "auditor", "technician")
def getLocationStatus(request):
    location_value = request.GET.get("location")
    location = Locations.objects.filter(location=location_value).first()
    if location is None:
        return Response({"message": "Location not found"}, status=status.HTTP_404_NOT_FOUND)
    return Response({"message": "Current Status", "data": int(location.status)})


@api_view(['GET'])
@roles_required("admin", "auditor", "technician")
def get_warehouse_snapshot(request):
    pallets_by_location = {
        pallet["location"]: {
            "barcode": pallet["barcode"],
            "item_name": pallet["item_name"],
            "quantity": pallet["quantity"],
            "location": pallet["location"],
        }
        for pallet in Pallets.objects.values("barcode", "item_name", "quantity", "location")
    }
    locations = [
        {
            "location": row["location"],
            "status": int(row["status"]),
            "pallet": pallets_by_location.get(row["location"]),
        }
        for row in Locations.objects.values("location", "status").order_by("location")
    ]
    return Response({"locations": locations}, headers={"Cache-Control": "no-store"})

