from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from api.models import History, Pallets


class Command(BaseCommand):
    help = "Add one reproducible week of synthetic occupancy history when History is empty."

    def handle(self, *args, **options):
        if History.objects.exists():
            self.stdout.write("History already contains records; no sample rows were added.")
            return

        pallets = list(Pallets.objects.order_by("pallet_number"))
        if not pallets:
            raise CommandError("Create at least one pallet before seeding audit history.")

        today = timezone.localdate()
        next_id = (History.objects.order_by("-srno").values_list("srno", flat=True).first() or 0) + 1
        rows = []
        for day_offset in range(7):
            day = today - timedelta(days=6 - day_offset)
            day_start = timezone.make_aware(datetime.combine(day, time.min))
            day_end = day_start + timedelta(days=1)
            active_count = min(len(pallets), day_offset % len(pallets) + 1)
            for pallet in pallets[:active_count]:
                rows.append(History(
                    srno=next_id,
                    pallet_number_id=pallet.pallet_number,
                    location=pallet.location,
                    time_in=int(day_start.timestamp()),
                    time_out=int(day_end.timestamp()),
                ))
                next_id += 1

        with transaction.atomic():
            if History.objects.exists():
                self.stdout.write("History was populated concurrently; no sample rows were added.")
                return
            History.objects.bulk_create(rows)
        self.stdout.write(self.style.SUCCESS(f"Added {len(rows)} synthetic history rows for the past seven days."))
