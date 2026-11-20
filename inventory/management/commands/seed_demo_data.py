
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count

from accounts.models import Department, Role, User
from inventory.models import Asset, AssetCategory, Location
from support.models import RequestActivity, SupportRequest


class Command(BaseCommand):
    help = "Generate repeatable synthetic HotelTech Assist demonstration data."

    @staticmethod
    def upsert_demo_user(
        username,
        first_name,
        last_name,
        role,
        department,
    ):
        work_email = (
            f"{username.replace('_', '.')}@hoteltechassist.example"
        )

        user, created = User.objects.update_or_create(
            username=username,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "work_email": work_email,
                "email": work_email,
                "role": role,
                "department": department,
                "is_active": True,
            },
        )

        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])

        return user, created

    @staticmethod
    def ensure_activity(request, user, activity_type, details):
        _, created = RequestActivity.objects.get_or_create(
            request=request,
            user=user,
            activity_type=activity_type,
            details=details,
        )
        return created

    @transaction.atomic
    def handle(self, *args, **options):

        # ---------------------------------------------------------
        # 1. Retrieve existing reference data.
        # ---------------------------------------------------------

        roles = {
            name: Role.objects.get(role_name=name)
            for name in ("Staff", "Technician", "Manager")
        }

        departments = {
            name: Department.objects.get(department_name=name)
            for name in (
                "Reception",
                "Front Office",
                "Housekeeping",
                "Food and Beverage",
                "IT Helpdesk",
                "IT Management",
                "Management",
                "Reservations",
                "Security",
                "Engineering and Maintenance",
            )
        }

        location_codes = [
            "FRONT-DESK",
            "RECEPTION",
            "OFFICE",
            "RESTAURANT",
            "CONFERENCE",
            "GUEST-FLOOR",
            "PLANT-ROOM",
            "BACK-OF-HOUSE",
        ]

        locations = {
            code: Location.objects.get(location_code=code)
            for code in location_codes
        }

        category_specs = [
            ("Computers and Laptops", "LAP"),
            ("Printers and Scanners", "PRN"),
            ("Network Equipment", "NET"),
            ("Telephony", "TEL"),
            ("Point of Sale", "POS"),
            ("Audio Visual", "AV"),
            ("Electronic Locks", "LOCK"),
            ("Servers and Storage", "SRV"),
        ]

        categories = {
            name: AssetCategory.objects.get(category_name=name)
            for name, _ in category_specs
        }

        # ---------------------------------------------------------
        # 2. Create synthetic user accounts.
        # ---------------------------------------------------------

        newly_created_users = []
        staff_users = []
        technician_users = []
        manager_users = []

        staff_specs = [
            (
                "demo_staff_reception",
                "Olivia",
                "Bennett",
                "Reception",
            ),
            (
                "demo_staff_frontoffice",
                "Noah",
                "Chen",
                "Front Office",
            ),
            (
                "demo_staff_housekeeping",
                "Ava",
                "Patel",
                "Housekeeping",
            ),
            (
                "demo_staff_foodbev",
                "Liam",
                "Walker",
                "Food and Beverage",
            ),
            (
                "demo_staff_reservations",
                "Mia",
                "Thompson",
                "Reservations",
            ),
            (
                "demo_staff_security",
                "Ethan",
                "Brooks",
                "Security",
            ),
        ]

        technician_specs = [
            ("demo_tech_01", "Jordan", "Lee"),
            ("demo_tech_02", "Priya", "Shah"),
            ("demo_tech_03", "Oliver", "Martin"),
        ]

        manager_specs = [
            ("demo_manager_01", "Grace", "Taylor", "IT Management"),
            ("demo_manager_02", "Lucas", "Wright", "Management"),
        ]

        for username, first, last, department_name in staff_specs:
            user, created = self.upsert_demo_user(
                username,
                first,
                last,
                roles["Staff"],
                departments[department_name],
            )
            staff_users.append(user)

            if created:
                newly_created_users.append(username)

        for username, first, last in technician_specs:
            user, created = self.upsert_demo_user(
                username,
                first,
                last,
                roles["Technician"],
                departments["IT Helpdesk"],
            )
            technician_users.append(user)

            if created:
                newly_created_users.append(username)

        for username, first, last, department_name in manager_specs:
            user, created = self.upsert_demo_user(
                username,
                first,
                last,
                roles["Manager"],
                departments[department_name],
            )
            manager_users.append(user)

            if created:
                newly_created_users.append(username)

        users_created = len(newly_created_users)

        # ---------------------------------------------------------
        # 3. Generate 40 assets across eight categories.
        # ---------------------------------------------------------

        asset_status_sequence = (
            [Asset.AssetStatus.ACTIVE] * 30
            + [Asset.AssetStatus.UNDER_MAINTENANCE] * 5
            + [Asset.AssetStatus.INACTIVE] * 3
            + [Asset.AssetStatus.RETIRED] * 2
        )

        all_assets = []
        assets_by_category = []
        assets_created = 0

        for category_index, (category_name, prefix) in enumerate(
            category_specs
        ):
            category_assets = []

            for ordinal in range(1, 6):
                asset_index = len(all_assets)

                location_code = location_codes[
                    (asset_index * 3 + category_index) % 8
                ]

                asset_status = asset_status_sequence[
                    (asset_index * 13) % 40
                ]

                asset_tag = f"DEMO-{prefix}-{ordinal:03d}"

                asset, created = Asset.objects.update_or_create(
                    asset_tag=asset_tag,
                    defaults={
                        "category": categories[category_name],
                        "location": locations[location_code],
                        "asset_status": asset_status,
                    },
                )

                if created:
                    assets_created += 1

                all_assets.append(asset)
                category_assets.append(asset)

            assets_by_category.append(category_assets)

        # Select 20 recurring-incident assets distributed across
        # the eight categories.
        recurrent_order = []

        for slot in range(2):
            for category_assets in assets_by_category:
                recurrent_order.append(category_assets[slot])

        for category_index in (0, 2, 4, 6):
            recurrent_order.append(
                assets_by_category[category_index][2]
            )

        if len(recurrent_order) != 20:
            raise CommandError(
                "The recurring-asset selection is incorrect."
            )

        frequent_assets = recurrent_order[::2]
        moderate_assets = recurrent_order[1::2]

        recurrent_ids = {
            asset.pk for asset in recurrent_order
        }

        single_assets = [
            asset
            for asset in all_assets
            if asset.pk not in recurrent_ids
        ]

        # ---------------------------------------------------------
        # 4. Define synthetic recurring fault descriptions.
        # ---------------------------------------------------------

        issue_descriptions = {
            "Computers and Laptops": (
                "Workstation intermittently freezes during "
                "guest check-in."
            ),
            "Printers and Scanners": (
                "Printer intermittently jams during "
                "document printing."
            ),
            "Network Equipment": (
                "Network switch intermittently loses "
                "connectivity."
            ),
            "Telephony": (
                "Telephone intermittently loses audio "
                "during calls."
            ),
            "Point of Sale": (
                "POS terminal intermittently loses "
                "connection to the payment network."
            ),
            "Audio Visual": (
                "Projector intermittently loses its "
                "video signal."
            ),
            "Electronic Locks": (
                "Electronic door-lock reader intermittently "
                "fails to recognise key cards."
            ),
            "Servers and Storage": (
                "Storage server intermittently reports "
                "disk-access errors."
            ),
        }

        request_specs = []

        # Ten assets with five incidents each: 50 requests.
        for scenario_number, asset in enumerate(
            frequent_assets, start=1
        ):
            category_name = asset.category.category_name
            issue = issue_descriptions[category_name]
            scenario_code = f"R{scenario_number:02d}"

            for incident_number in range(1, 6):
                description = (
                    f"[DEMO-{scenario_code}-INC-{incident_number:02d}] "
                    f"{issue}"
                )

                request_specs.append({
                    "description": description,
                    "asset": asset,
                    "location": asset.location,
                })

        # Ten assets with three incidents each: 30 requests.
        for scenario_number, asset in enumerate(
            moderate_assets, start=11
        ):
            category_name = asset.category.category_name
            issue = issue_descriptions[category_name]
            scenario_code = f"R{scenario_number:02d}"

            for incident_number in range(1, 4):
                description = (
                    f"[DEMO-{scenario_code}-INC-{incident_number:02d}] "
                    f"{issue}"
                )

                request_specs.append({
                    "description": description,
                    "asset": asset,
                    "location": asset.location,
                })

        # Twenty assets with one incident each: 20 requests.
        for scenario_number, asset in enumerate(
            single_assets, start=1
        ):
            category_name = asset.category.category_name
            issue = issue_descriptions[category_name]

            description = (
                f"[DEMO-S{scenario_number:02d}-INC-01] "
                f"One-off issue: {issue}"
            )

            request_specs.append({
                "description": description,
                "asset": asset,
                "location": asset.location,
            })

        # ---------------------------------------------------------
        # 5. Generate 20 location-wide requests without an asset.
        # ---------------------------------------------------------

        unlinked_issues = [
            "Guest Wi-Fi connectivity interruption affecting "
            "multiple guest rooms.",
            "Property management system unavailable at the "
            "front desk.",
            "Intermittent network outage affecting several "
            "hotel departments.",
            "Shared reception workstation login service "
            "unavailable.",
            "Payment gateway connectivity interruption "
            "reported by restaurant staff.",
            "Shared printer service unavailable across the "
            "front office.",
            "Guest-floor wireless connectivity degradation.",
            "Conference room network access unavailable "
            "during an event.",
            "Telephone service interruption affecting "
            "multiple guest rooms.",
            "Central authentication service intermittently "
            "rejecting employee logins.",
            "Kitchen order display service unavailable.",
            "Hotel email service intermittently unavailable.",
            "Network connectivity interruption affecting "
            "multiple security workstations.",
            "Reservations application unavailable to "
            "front office staff.",
            "Shared file service temporarily inaccessible "
            "to hotel departments.",
            "Building-wide printing service interruption.",
            "Guest check-in application intermittently "
            "unavailable.",
            "Network interruption affecting multiple "
            "conference room devices.",
            "Staff wireless access interruption in "
            "back-of-house areas.",
            "Central monitoring application unavailable "
            "to the IT team.",
        ]

        for scenario_number, issue in enumerate(
            unlinked_issues, start=1
        ):
            location_code = location_codes[
                (scenario_number * 3) % 8
            ]

            description = (
                f"[DEMO-U{scenario_number:02d}] {issue}"
            )

            request_specs.append({
                "description": description,
                "asset": None,
                "location": locations[location_code],
            })

        # ---------------------------------------------------------
        # 6. Assign deterministic priorities and statuses.
        # ---------------------------------------------------------

        status_pattern = (
            [SupportRequest.Status.OPEN] * 30
            + [SupportRequest.Status.IN_PROGRESS] * 30
            + [SupportRequest.Status.ON_HOLD] * 18
            + [SupportRequest.Status.RESOLVED] * 24
            + [SupportRequest.Status.CLOSED] * 18
        )

        priority_pattern = (
            [SupportRequest.Priority.LOW] * 18
            + [SupportRequest.Priority.MEDIUM] * 42
            + [SupportRequest.Priority.HIGH] * 42
            + [SupportRequest.Priority.CRITICAL] * 18
        )

        if len(request_specs) != 120:
            raise CommandError(
                f"Expected 120 requests, received {len(request_specs)}."
            )

        status_transitions = {
            SupportRequest.Status.IN_PROGRESS: [
                ("OPEN", "IN_PROGRESS"),
            ],
            SupportRequest.Status.ON_HOLD: [
                ("OPEN", "IN_PROGRESS"),
                ("IN_PROGRESS", "ON_HOLD"),
            ],
            SupportRequest.Status.RESOLVED: [
                ("OPEN", "IN_PROGRESS"),
                ("IN_PROGRESS", "RESOLVED"),
            ],
            SupportRequest.Status.CLOSED: [
                ("OPEN", "IN_PROGRESS"),
                ("IN_PROGRESS", "RESOLVED"),
                ("RESOLVED", "CLOSED"),
            ],
        }

        note_templates = [
            "Initial checks completed; monitoring for recurrence.",
            "Affected department has been updated.",
            "Replacement equipment is being assessed.",
            "Further technical investigation is required.",
        ]

        requests_created = 0
        activities_created = 0

        for request_number, spec in enumerate(
            request_specs, start=1
        ):
            pattern_index = request_number - 1

            status = status_pattern[
                (pattern_index * 37) % 120
            ]

            priority = priority_pattern[
                (pattern_index * 41) % 120
            ]

            reporter = staff_users[
                pattern_index % len(staff_users)
            ]

            manager = manager_users[
                pattern_index % len(manager_users)
            ]

            # A proportion of open requests remain unassigned.
            if (
                status == SupportRequest.Status.OPEN
                and request_number % 3 == 0
            ):
                technician = None
            else:
                technician = technician_users[
                    pattern_index % len(technician_users)
                ]

            support_request, created = (
                SupportRequest.objects.update_or_create(
                    description=spec["description"],
                    defaults={
                        "reporter": reporter,
                        "assigned_to": technician,
                        "asset": spec["asset"],
                        "location": spec["location"],
                        "priority": priority,
                        "status": status,
                    },
                )
            )

            if created:
                requests_created += 1

            # Record request creation.
            activities_created += self.ensure_activity(
                support_request,
                reporter,
                "CREATED",
                "Demonstration dataset: synthetic support request submitted.",
            )

            # Record technician assignment where applicable.
            if technician:
                activities_created += self.ensure_activity(
                    support_request,
                    manager,
                    "ASSIGNED",
                    (
                        "Demonstration dataset: assigned to "
                        f"{technician.username}."
                    ),
                )

            # Create a plausible status history.
            transitions = status_transitions.get(status, [])

            for previous_status, new_status in transitions:

                actor = (
                    manager
                    if new_status == SupportRequest.Status.CLOSED
                    else technician
                )

                if actor is None:
                    raise CommandError(
                        "A status history requires an assigned technician."
                    )

                activities_created += self.ensure_activity(
                    support_request,
                    actor,
                    "STATUS_UPDATED",
                    (
                        "Demonstration history: status changed "
                        f"from {previous_status} to {new_status}."
                    ),
                )

            # Add 20 demonstration notes across the dataset.
            if request_number % 6 == 0:
                note = note_templates[
                    (request_number // 6 - 1)
                    % len(note_templates)
                ]

                activities_created += self.ensure_activity(
                    support_request,
                    manager,
                    "NOTE",
                    f"Demonstration note: {note}",
                )

        # ---------------------------------------------------------
        # 7. Validate dataset integrity and expected distributions.
        # ---------------------------------------------------------

        demo_requests = SupportRequest.objects.filter(
            description__startswith="[DEMO-"
        )

        demo_assets = Asset.objects.filter(
            asset_tag__startswith="DEMO-"
        )

        demo_users = User.objects.filter(
            username__startswith="demo_"
        )

        status_totals = dict(
            demo_requests.values("status")
            .annotate(total=Count("id"))
            .values_list("status", "total")
        )

        priority_totals = dict(
            demo_requests.values("priority")
            .annotate(total=Count("id"))
            .values_list("priority", "total")
        )

        asset_status_totals = dict(
            demo_assets.values("asset_status")
            .annotate(total=Count("id"))
            .values_list("asset_status", "total")
        )

        grouped_asset_counts = (
            demo_requests.filter(asset__isnull=False)
            .values("asset_id")
            .annotate(total=Count("id"))
        )

        recurring_asset_count = grouped_asset_counts.filter(
            total__gte=2
        ).count()

        single_incident_asset_count = grouped_asset_counts.filter(
            total=1
        ).count()

        unlinked_request_count = demo_requests.filter(
            asset__isnull=True
        ).count()

        expected_status_totals = {
            "OPEN": 30,
            "IN_PROGRESS": 30,
            "ON_HOLD": 18,
            "RESOLVED": 24,
            "CLOSED": 18,
        }

        expected_priority_totals = {
            "LOW": 18,
            "MEDIUM": 42,
            "HIGH": 42,
            "CRITICAL": 18,
        }

        expected_asset_status_totals = {
            "ACTIVE": 30,
            "MAINTENANCE": 5,
            "INACTIVE": 3,
            "RETIRED": 2,
        }

        if demo_users.count() != 11:
            raise CommandError("Expected exactly 11 demo user accounts.")

        if demo_assets.count() != 40:
            raise CommandError("Expected exactly 40 demo assets.")

        if demo_requests.count() != 120:
            raise CommandError("Expected exactly 120 demo requests.")

        if recurring_asset_count != 20:
            raise CommandError(
                "Expected exactly 20 recurring-incident assets."
            )

        if single_incident_asset_count != 20:
            raise CommandError(
                "Expected exactly 20 single-incident assets."
            )

        if unlinked_request_count != 20:
            raise CommandError(
                "Expected exactly 20 requests without an asset."
            )

        if status_totals != expected_status_totals:
            raise CommandError(
                f"Unexpected status distribution: {status_totals}"
            )

        if priority_totals != expected_priority_totals:
            raise CommandError(
                f"Unexpected priority distribution: {priority_totals}"
            )

        if asset_status_totals != expected_asset_status_totals:
            raise CommandError(
                "Unexpected asset status distribution: "
                f"{asset_status_totals}"
            )

        # ---------------------------------------------------------
        # 8. Display results.
        # ---------------------------------------------------------

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "HotelTech Assist demonstration dataset validated."
            )
        )

        self.stdout.write(
            f"Demo users created during this run: {users_created}"
        )
        self.stdout.write(
            f"Demo assets created during this run: {assets_created}"
        )
        self.stdout.write(
            f"Support requests created during this run: {requests_created}"
        )
        self.stdout.write(
            f"Activity records created during this run: {activities_created}"
        )

        self.stdout.write("")
        self.stdout.write("=== DATASET TOTALS ===")
        self.stdout.write(f"Demo users: {demo_users.count()}")
        self.stdout.write(f"Demo assets: {demo_assets.count()}")
        self.stdout.write(f"Demo support requests: {demo_requests.count()}")
        self.stdout.write(
            "Demo activity records: "
            f"{RequestActivity.objects.filter(request__in=demo_requests).count()}"
        )

        self.stdout.write("")
        self.stdout.write("=== REQUEST STATUS DISTRIBUTION ===")

        for status, total in sorted(status_totals.items()):
            self.stdout.write(f"{status}: {total}")

        self.stdout.write("")
        self.stdout.write("=== REQUEST PRIORITY DISTRIBUTION ===")

        for priority, total in sorted(priority_totals.items()):
            self.stdout.write(f"{priority}: {total}")

        self.stdout.write("")
        self.stdout.write("=== ASSET STATUS DISTRIBUTION ===")

        for asset_status, total in sorted(
            asset_status_totals.items()
        ):
            self.stdout.write(f"{asset_status}: {total}")

        self.stdout.write("")
        self.stdout.write("=== REPORTING CONTROLS ===")
        self.stdout.write(
            f"Recurring-incident assets: {recurring_asset_count}"
        )
        self.stdout.write(
            f"Single-incident assets: {single_incident_asset_count}"
        )
        self.stdout.write(
            f"Requests without an asset: {unlinked_request_count}"
        )

        if newly_created_users:
            self.stdout.write("")
            self.stdout.write(
                self.style.WARNING(
                    "Set passwords for the new demo accounts before "
                    "testing browser logins:"
                )
            )

            for username in newly_created_users:
                self.stdout.write(
                    f"python manage.py changepassword {username}"
                )
