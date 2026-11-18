
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Role
from inventory.models import Location, AssetCategory
from accounts.models import Department, Role


class Command(BaseCommand):
    help = "Populate HotelTech Assist with initial fictional data."

    @transaction.atomic
    def handle(self, *args, **options):

        roles = [
            ("Staff", "Hotel employees who submit support requests."),
            ("Technician", "Technical staff who manage and resolve requests."),
            ("Manager", "Supervisors who monitor requests and assets."),
            ("Administrator", "System administration and user management."),
        ]

        departments = [
            (
                "Reception",
                "reception@hoteltechassist.com.au",
                "Reception operations and guest-facing support.",
            ),
            (
                "Front Office",
                "frontoffice@hoteltechassist.com.au",
                "Front office operations and coordination.",
            ),
            (
                "IT Helpdesk",
                "ithelpdesk@hoteltechassist.com.au",
                "Technical support and incident management.",
            ),
            (
                "IT Management",
                "itmanagement@hoteltechassist.com.au",
                "IT operations and technical oversight.",
            ),
            (
                "Housekeeping",
                "housekeeping@hoteltechassist.com.au",
                "Housekeeping operations.",
            ),
            (
                "Food and Beverage",
                "foodbeverage@hoteltechassist.com.au",
                "Restaurant and food service operations.",
            ),
            (
                "Engineering and Maintenance",
                "engineering@hoteltechassist.com.au",
                "Building systems and equipment maintenance.",
            ),
            (
                "Management",
                "management@hoteltechassist.com.au",
                "Hotel management and supervision.",
            ),
            (
                "Security",
                "security@hoteltechassist.com.au",
                "Security operations.",
            ),
            (
                "Reservations",
                "reservations@hoteltechassist.com.au",
                "Guest reservations and booking coordination.",
            ),
        ]

        locations = [
            "FRONT-DESK",
            "RECEPTION",
            "OFFICE",
            "RESTAURANT",
            "CONFERENCE",
            "GUEST-FLOOR",
            "PLANT-ROOM",
            "BACK-OF-HOUSE",
        ]

        categories = [
            "Computers and Laptops",
            "Printers and Scanners",
            "Network Equipment",
            "Telephony",
            "Point of Sale",
            "Audio Visual",
            "Electronic Locks",
            "Servers and Storage",
        ]

        for role_name, description in roles:
            Role.objects.update_or_create(
                role_name=role_name,
                defaults={"description": description},
            )
        
        for department_name, contact_email, description in departments:
            Department.objects.update_or_create(
                department_name=department_name,
                defaults={
                    "contact_email": contact_email,
                    "description": description,
                },
            )

        for location_code in locations:
            Location.objects.get_or_create(
                location_code=location_code
            )

        for category_name in categories:
            AssetCategory.objects.get_or_create(
                category_name=category_name
            )

        self.stdout.write(
            self.style.SUCCESS(
                "HotelTech Assist initial data populated successfully."
            )
        )
