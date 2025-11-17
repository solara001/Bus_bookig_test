"""
Django management command to seed mock bus data for testing.
Usage: python manage.py seed_buses
"""

from django.core.management.base import BaseCommand
from reservations.models import Bus


class Command(BaseCommand):
    help = "Seeds the database with mock bus data for testing"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing bus data before seeding",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            deleted_count = Bus.objects.all().delete()[0]
            self.stdout.write(
                self.style.WARNING(f"Deleted {deleted_count} existing bus(es)")
            )

        # Define mock bus data
        buses_data = [
            {
                "bus_no": "BUS-001",
                "start_point": "CityA",
                "end_point": "CityB",
                "total_seats": 40,
                "reserved_ladies": 4,
                "reserved_govt": 2,
            },
            {
                "bus_no": "BUS-002",
                "start_point": "Delhi",
                "end_point": "Mumbai",
                "total_seats": 50,
                "reserved_ladies": 5,
                "reserved_govt": 3,
            },
            {
                "bus_no": "BUS-003",
                "start_point": "Bangalore",
                "end_point": "Chennai",
                "total_seats": 45,
                "reserved_ladies": 4,
                "reserved_govt": 2,
            },
            {
                "bus_no": "BUS-004",
                "start_point": "Hyderabad",
                "end_point": "Pune",
                "total_seats": 35,
                "reserved_ladies": 3,
                "reserved_govt": 2,
            },
            {
                "bus_no": "BUS-005",
                "start_point": "Kolkata",
                "end_point": "Ahmedabad",
                "total_seats": 55,
                "reserved_ladies": 6,
                "reserved_govt": 4,
            },
        ]

        created_count = 0
        skipped_count = 0

        for bus_data in buses_data:
            bus, created = Bus.objects.get_or_create(
                bus_no=bus_data["bus_no"],
                defaults={
                    "start_point": bus_data["start_point"],
                    "end_point": bus_data["end_point"],
                    "total_seats": bus_data["total_seats"],
                    "reserved_ladies": bus_data["reserved_ladies"],
                    "reserved_govt": bus_data["reserved_govt"],
                },
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created bus: {bus.bus_no} ({bus.start_point} ⇆ {bus.end_point})')
                )
            else:
                skipped_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Skipped bus: {bus.bus_no} (already exists)')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"\n✓ Successfully processed {len(buses_data)} bus(es): "
                f"{created_count} created, {skipped_count} skipped"
            )
        )

