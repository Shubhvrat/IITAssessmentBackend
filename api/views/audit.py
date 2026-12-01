from datetime import datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..models import History, Locations, Pallets
from ..permissions import roles_required


@api_view(["GET"])
@roles_required("admin", "auditor")
def audit_dashboard(request):
    location_rows = list(Locations.objects.values("location", "status").order_by("location"))
    statuses = [int(row["status"]) for row in location_rows]
    total = len(location_rows)
    occupied = statuses.count(1)
    free = statuses.count(0)
    locked = statuses.count(2)

    today = timezone.localdate()
    dates = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    current_time = timezone.now()
    first_day_start = timezone.make_aware(datetime.combine(dates[0], time.min))
    current_cutoff = int(current_time.timestamp())
    first_cutoff = int(first_day_start.timestamp())
    history_rows = list(
        History.objects.filter(time_in__lte=current_cutoff)
        .filter(Q(time_out=0) | Q(time_out__gte=first_cutoff))
        .values_list("pallet_number_id", "time_in", "time_out")
    )

    daily_history = []
    for day in dates[:-1]:
        cutoff = int(timezone.make_aware(datetime.combine(day, time.max)).timestamp())
        day_occupied = len({
            pallet_id
            for pallet_id, time_in, time_out in history_rows
            if time_in <= cutoff and (time_out == 0 or time_out > cutoff)
        })
        daily_history.append({
            "date": day.isoformat(),
            "occupied": day_occupied,
            "free": max(total - day_occupied, 0),
        })
    daily_history.append({
        "date": today.isoformat(),
        "occupied": occupied,
        "free": max(total - occupied, 0),
    })

    pallets = list(Pallets.objects.exclude(location="A1").order_by("location").values(
        "pallet_number", "barcode", "item_name", "quantity", "location"
    ))

    return Response({
        "current": {
            "total_locations": total,
            "occupied": occupied,
            "free": free,
            "locked": locked,
            "occupancy_percent": round(occupied * 100 / total, 1) if total else 0,
        },
        "occupancy_history": daily_history,
        "pallets": pallets,
        "daily_definition": "Each past day is the number of pallets stored at day end in the configured Django timezone, calculated from History.Time_In and Time_Out as Unix seconds. Today's value is the current Locations.Status snapshot. Free capacity is total storage locations minus occupied locations; A1 is excluded.",
        "history_available": History.objects.exists(),
    })
