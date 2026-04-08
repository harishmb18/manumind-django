from django.core.management.base import BaseCommand, CommandError
from django.test import Client

from app.models import Machine, MaintenanceLog, Plant, ProductionLog, Shift, User


class Command(BaseCommand):
    help = "Exercise the main website flows using Django's test client."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True, help="User email for login.")
        parser.add_argument("--password", required=True, help="User password for login.")

    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        password = options["password"]

        try:
            user = User.objects.select_related("organization").get(email=email)
        except User.DoesNotExist as exc:
            raise CommandError(f"No user found for email {email}.") from exc

        if not Plant.objects.filter(organization=user.organization).exists():
            raise CommandError("No plant data found. Run seed_demo_data first.")

        self._cleanup_temp_data(user)

        client = Client(HTTP_HOST="localhost")

        self._expect(client.get("/about/"), 200, "GET /about/")
        self._expect(client.get("/login/"), 200, "GET /login/")
        login_response = client.post(
            "/login/",
            {"email": email, "password": password},
            follow=False,
        )
        self._expect(login_response, 302, "POST /login/")

        for path in [
            "/",
            "/executive/",
            "/plants/",
            "/plants/create/",
            "/machines/",
            "/machines/create/",
            "/shifts/",
            "/shifts/create/",
            "/production/",
            "/production/create/",
            "/maintenance/",
            "/maintenance/create/",
            "/admin/",
        ]:
            self._expect(client.get(path), 200, f"GET {path}")

        temp_plant = self._plant_crud(client)
        temp_machine = self._machine_crud(client, temp_plant)
        temp_shift = self._shift_crud(client, temp_plant)
        temp_log = self._production_crud(client, temp_machine, temp_shift)
        self._maintenance_crud(client, temp_machine)

        self._expect(client.post(f"/production/delete/{temp_log.id}/", follow=False), 302, "POST production delete")
        self._expect(client.post(f"/shifts/delete/{temp_shift.id}/", follow=False), 302, "POST shift delete")
        self._expect(client.post(f"/machines/delete/{temp_machine.id}/", follow=False), 302, "POST machine delete")
        self._expect(client.post(f"/plants/delete/{temp_plant.id}/", follow=False), 302, "POST plant delete")

        self._expect(client.get("/logout/"), 200, "GET /logout/")
        self._expect(client.get("/"), 302, "GET / after logout")

        self._cleanup_temp_data(user)
        self.stdout.write(self.style.SUCCESS("Smoke test completed successfully."))

    def _cleanup_temp_data(self, user):
        temp_machine_names = [
            "Temp Validation Machine",
            "Temp Validation Machine Updated",
        ]
        temp_shift_names = [
            "Temp Validation Shift",
            "Temp Validation Shift Updated",
        ]
        temp_plant_names = [
            "Temp Validation Plant",
            "Temp Validation Plant Updated",
        ]

        MaintenanceLog.objects.filter(
            organization=user.organization,
            description__in=[
                "Validation maintenance record",
                "Validation maintenance record updated",
            ],
        ).delete()
        ProductionLog.objects.filter(
            organization=user.organization,
            machine__name__in=temp_machine_names,
        ).delete()
        Shift.objects.filter(
            organization=user.organization,
            shift_name__in=temp_shift_names,
        ).delete()
        Machine.objects.filter(
            organization=user.organization,
            name__in=temp_machine_names,
        ).delete()
        Plant.objects.filter(
            organization=user.organization,
            name__in=temp_plant_names,
        ).delete()

    def _plant_crud(self, client):
        create_response = client.post(
            "/plants/create/",
            {"name": "Temp Validation Plant", "location": "Validation City"},
            follow=False,
        )
        self._expect(create_response, 302, "POST /plants/create/")
        plant = Plant.objects.get(name="Temp Validation Plant")

        edit_response = client.post(
            f"/plants/edit/{plant.id}/",
            {"name": "Temp Validation Plant Updated", "location": "Validation City"},
            follow=False,
        )
        self._expect(edit_response, 302, "POST /plants/edit/")
        plant.refresh_from_db()
        return plant

    def _machine_crud(self, client, plant):
        create_response = client.post(
            "/machines/create/",
            {
                "name": "Temp Validation Machine",
                "plant": plant.id,
                "machine_type": "Validator",
                "cost_per_hour": "100.00",
            },
            follow=False,
        )
        self._expect(create_response, 302, "POST /machines/create/")
        machine = Machine.objects.get(name="Temp Validation Machine")

        edit_response = client.post(
            f"/machines/edit/{machine.id}/",
            {
                "name": "Temp Validation Machine Updated",
                "plant": plant.id,
                "machine_type": "Validator",
                "cost_per_hour": "110.00",
            },
            follow=False,
        )
        self._expect(edit_response, 302, "POST /machines/edit/")
        machine.refresh_from_db()
        return machine

    def _shift_crud(self, client, plant):
        create_response = client.post(
            "/shifts/create/",
            {
                "shift_name": "Temp Validation Shift",
                "plant": plant.id,
                "start_time": "08:00",
                "end_time": "16:00",
            },
            follow=False,
        )
        self._expect(create_response, 302, "POST /shifts/create/")
        shift = Shift.objects.get(shift_name="Temp Validation Shift")

        edit_response = client.post(
            f"/shifts/edit/{shift.id}/",
            {
                "shift_name": "Temp Validation Shift Updated",
                "plant": plant.id,
                "start_time": "09:00",
                "end_time": "17:00",
            },
            follow=False,
        )
        self._expect(edit_response, 302, "POST /shifts/edit/")
        shift.refresh_from_db()
        return shift

    def _production_crud(self, client, machine, shift):
        create_response = client.post(
            "/production/create/",
            {
                "machine": machine.id,
                "shift": shift.id,
                "production_date": "2026-04-08",
                "units_produced": "120",
                "downtime_minutes": "15",
                "energy_consumed": "80.50",
            },
            follow=False,
        )
        self._expect(create_response, 302, "POST /production/create/")
        log = ProductionLog.objects.get(machine=machine, shift=shift, production_date="2026-04-08")

        self._expect(client.get(f"/production/edit/{log.id}/"), 200, "GET /production/edit/")
        edit_response = client.post(
            f"/production/edit/{log.id}/",
            {
                "machine": machine.id,
                "shift": shift.id,
                "production_date": "2026-04-08",
                "units_produced": "135",
                "downtime_minutes": "12",
                "energy_consumed": "84.25",
            },
            follow=False,
        )
        self._expect(edit_response, 302, "POST /production/edit/")
        log.refresh_from_db()
        return log

    def _maintenance_crud(self, client, machine):
        create_response = client.post(
            "/maintenance/create/",
            {
                "machine": machine.id,
                "maintenance_type": "Preventive",
                "description": "Validation maintenance record",
                "downtime_minutes": "20",
                "cost": "1500.00",
                "maintenance_date": "2026-04-08",
            },
            follow=False,
        )
        self._expect(create_response, 302, "POST /maintenance/create/")
        maintenance = MaintenanceLog.objects.get(
            machine=machine,
            maintenance_date="2026-04-08",
            description="Validation maintenance record",
        )

        edit_response = client.post(
            f"/maintenance/edit/{maintenance.id}/",
            {
                "machine": machine.id,
                "maintenance_type": "Corrective",
                "description": "Validation maintenance record updated",
                "downtime_minutes": "25",
                "cost": "1600.00",
                "maintenance_date": "2026-04-08",
            },
            follow=False,
        )
        self._expect(edit_response, 302, "POST /maintenance/edit/")
        self._expect(client.post(f"/maintenance/delete/{maintenance.id}/", follow=False), 302, "POST /maintenance/delete/")

    def _expect(self, response, expected_status, label):
        if response.status_code != expected_status:
            raise CommandError(
                f"{label} returned {response.status_code}, expected {expected_status}."
            )
