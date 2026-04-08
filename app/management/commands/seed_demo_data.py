from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from app.analytics.alert_engine import evaluate_machine_alerts
from app.analytics.kpi_engine import calculate_oee, calculate_shift_minutes, quantize_kpi
from app.models import (
    Alert,
    CostConfiguration,
    Machine,
    MachineDailyMetric,
    MaintenanceLog,
    Plant,
    ProductionLog,
    Role,
    Shift,
    User,
    UserRole,
)


class Command(BaseCommand):
    help = "Seed demo data for an organization's user account."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True, help="User email to seed data for.")
        parser.add_argument(
            "--password",
            required=False,
            help="Optional password to set on the user before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        password = options.get("password")

        try:
            user = User.objects.select_related("organization").get(email=email)
        except User.DoesNotExist as exc:
            raise CommandError(f"No user found for email {email}.") from exc

        if password:
            user.set_password(password)
            user.save(update_fields=["password"])
            self.stdout.write(self.style.SUCCESS("Updated the user's password."))

        admin_role, _ = Role.objects.get_or_create(
            organization=user.organization,
            role_name="Administrator",
        )
        UserRole.objects.get_or_create(user=user, role=admin_role)

        self._seed_cost_configuration(user)
        plants = self._seed_plants(user)
        machines = self._seed_machines(user, plants)
        shifts = self._seed_shifts(user, plants)
        self._seed_production(user, machines, shifts)
        self._seed_maintenance(user, machines)

        self.stdout.write(self.style.SUCCESS("Seed data completed successfully."))
        self.stdout.write(
            f"Plants={Plant.objects.filter(organization=user.organization).count()}, "
            f"Machines={Machine.objects.filter(organization=user.organization).count()}, "
            f"Shifts={Shift.objects.filter(organization=user.organization).count()}, "
            f"ProductionLogs={ProductionLog.objects.filter(organization=user.organization).count()}, "
            f"MaintenanceLogs={MaintenanceLog.objects.filter(organization=user.organization).count()}, "
            f"DailyMetrics={MachineDailyMetric.objects.filter(organization=user.organization).count()}, "
            f"Alerts={Alert.objects.filter(organization=user.organization).count()}"
        )

    def _seed_cost_configuration(self, user):
        CostConfiguration.objects.update_or_create(
            organization=user.organization,
            defaults={
                "energy_cost_per_unit": Decimal("8.50"),
                "labor_cost_per_hour": Decimal("420.00"),
            },
        )

    def _seed_plants(self, user):
        definitions = [
            ("Bengaluru Smart Plant", "Bengaluru"),
            ("Mysuru Assembly Unit", "Mysuru"),
            ("Hubballi Fabrication Center", "Hubballi"),
        ]
        plants = {}
        for name, location in definitions:
            plant, _ = Plant.objects.get_or_create(
                organization=user.organization,
                name=name,
                defaults={"location": location, "is_active": True},
            )
            if plant.location != location or not plant.is_active:
                plant.location = location
                plant.is_active = True
                plant.save(update_fields=["location", "is_active"])
            plants[name] = plant
        return plants

    def _seed_machines(self, user, plants):
        definitions = [
            ("CNC Alpha", plants["Bengaluru Smart Plant"], "CNC", Decimal("1350.00")),
            ("Press Beta", plants["Bengaluru Smart Plant"], "Hydraulic Press", Decimal("980.00")),
            ("Laser Sigma", plants["Bengaluru Smart Plant"], "Laser Cutter", Decimal("1225.00")),
            ("Assembly Gamma", plants["Mysuru Assembly Unit"], "Assembly Line", Decimal("760.00")),
            ("Boiler Delta", plants["Mysuru Assembly Unit"], "Boiler", Decimal("540.00")),
            ("Pack Epsilon", plants["Mysuru Assembly Unit"], "Packaging Cell", Decimal("610.00")),
            ("Forge Zeta", plants["Hubballi Fabrication Center"], "Forging Press", Decimal("1480.00")),
            ("Weld Eta", plants["Hubballi Fabrication Center"], "Robotic Welding", Decimal("1185.00")),
        ]
        machines = {}
        for name, plant, machine_type, cost in definitions:
            machine, _ = Machine.objects.get_or_create(
                organization=user.organization,
                name=name,
                defaults={
                    "plant": plant,
                    "machine_type": machine_type,
                    "cost_per_hour": cost,
                    "status": "ACTIVE",
                    "is_active": True,
                },
            )
            machine.plant = plant
            machine.machine_type = machine_type
            machine.cost_per_hour = cost
            machine.status = "ACTIVE"
            machine.is_active = True
            machine.save()
            machines[name] = machine
        return machines

    def _seed_shifts(self, user, plants):
        definitions = [
            ("Morning Shift", plants["Bengaluru Smart Plant"], time(6, 0), time(14, 0)),
            ("Evening Shift", plants["Bengaluru Smart Plant"], time(14, 0), time(22, 0)),
            ("Night Shift", plants["Mysuru Assembly Unit"], time(22, 0), time(6, 0)),
            ("Weekend Shift", plants["Hubballi Fabrication Center"], time(9, 0), time(17, 0)),
        ]
        shifts = {}
        for shift_name, plant, start_time, end_time in definitions:
            shift, _ = Shift.objects.get_or_create(
                organization=user.organization,
                shift_name=shift_name,
                defaults={
                    "plant": plant,
                    "start_time": start_time,
                    "end_time": end_time,
                },
            )
            shift.plant = plant
            shift.start_time = start_time
            shift.end_time = end_time
            shift.save()
            shifts[shift_name] = shift
        return shifts

    def _seed_production(self, user, machines, shifts):
        today = date.today()
        definitions = [
            ("CNC Alpha", "Morning Shift", today - timedelta(days=9), 460, 500, 18, Decimal("176.25")),
            ("Press Beta", "Evening Shift", today - timedelta(days=9), 295, 360, 92, Decimal("214.00")),
            ("Laser Sigma", "Evening Shift", today - timedelta(days=8), 415, 450, 28, Decimal("198.40")),
            ("Assembly Gamma", "Night Shift", today - timedelta(days=8), 520, 560, 125, Decimal("268.10")),
            ("Boiler Delta", "Night Shift", today - timedelta(days=7), 340, 360, 35, Decimal("164.35")),
            ("Pack Epsilon", "Morning Shift", today - timedelta(days=7), 610, 650, 20, Decimal("221.55")),
            ("Forge Zeta", "Weekend Shift", today - timedelta(days=6), 255, 320, 95, Decimal("185.75")),
            ("Weld Eta", "Weekend Shift", today - timedelta(days=6), 305, 340, 42, Decimal("192.90")),
            ("CNC Alpha", "Morning Shift", today - timedelta(days=5), 475, 505, 16, Decimal("181.30")),
            ("Press Beta", "Evening Shift", today - timedelta(days=4), 285, 355, 108, Decimal("216.80")),
            ("Assembly Gamma", "Night Shift", today - timedelta(days=4), 535, 570, 88, Decimal("271.45")),
            ("Boiler Delta", "Night Shift", today - timedelta(days=3), 355, 365, 24, Decimal("168.20")),
            ("Pack Epsilon", "Morning Shift", today - timedelta(days=2), 625, 650, 14, Decimal("224.95")),
            ("Forge Zeta", "Weekend Shift", today - timedelta(days=1), 248, 315, 112, Decimal("188.10")),
            ("Weld Eta", "Weekend Shift", today, 320, 345, 34, Decimal("197.60")),
        ]

        Alert.objects.filter(
            organization=user.organization,
            machine__in=list(machines.values()),
        ).delete()

        for (
            machine_name,
            shift_name,
            production_date,
            units,
            planned_units,
            downtime,
            energy,
        ) in definitions:
            machine = machines[machine_name]
            shift = shifts[shift_name]
            production_log, _ = ProductionLog.objects.update_or_create(
                organization=user.organization,
                machine=machine,
                shift=shift,
                production_date=production_date,
                defaults={
                    "plant": machine.plant,
                    "units_produced": units,
                    "planned_units": planned_units,
                    "downtime_minutes": downtime,
                    "energy_consumed": energy,
                },
            )

            planned_minutes = calculate_shift_minutes(shift.start_time, shift.end_time)
            availability, performance, quality, oee = calculate_oee(
                planned_minutes,
                production_log.downtime_minutes or 0,
                production_log.units_produced or 0,
                production_log.planned_units or 0,
            )

            MachineDailyMetric.objects.update_or_create(
                organization=user.organization,
                machine=machine,
                metric_date=production_date,
                defaults={
                    "availability": quantize_kpi(availability),
                    "performance": quantize_kpi(performance),
                    "quality": quantize_kpi(quality),
                    "oee": quantize_kpi(oee),
                },
            )

            for alert in evaluate_machine_alerts(availability, performance, oee):
                Alert.objects.update_or_create(
                    organization=user.organization,
                    machine=machine,
                    alert_type=alert["type"],
                    is_resolved=False,
                    defaults={
                        "message": alert["message"],
                        "severity": alert["severity"],
                    },
                )

    def _seed_maintenance(self, user, machines):
        today = date.today()
        definitions = [
            ("Press Beta", "Preventive", "Hydraulic line calibration and seal inspection.", 35, Decimal("4500.00"), today - timedelta(days=9)),
            ("Assembly Gamma", "Corrective", "Sensor alignment fix after intermittent stoppages.", 70, Decimal("6800.00"), today - timedelta(days=8)),
            ("Laser Sigma", "Preventive", "Optics cleaning and focus recalibration.", 28, Decimal("3200.00"), today - timedelta(days=8)),
            ("Boiler Delta", "Emergency", "Pressure valve replacement after overheating alert.", 95, Decimal("9100.00"), today - timedelta(days=7)),
            ("Pack Epsilon", "Preventive", "Conveyor belt tensioning and lubrication.", 24, Decimal("2100.00"), today - timedelta(days=6)),
            ("Forge Zeta", "Corrective", "Die alignment correction after dimensional drift.", 80, Decimal("7600.00"), today - timedelta(days=5)),
            ("Weld Eta", "Preventive", "Robot arm calibration and nozzle inspection.", 32, Decimal("3400.00"), today - timedelta(days=4)),
            ("CNC Alpha", "Preventive", "Spindle inspection and coolant flow validation.", 26, Decimal("2950.00"), today - timedelta(days=3)),
            ("Press Beta", "Corrective", "Seal kit replacement after pressure instability.", 66, Decimal("5400.00"), today - timedelta(days=2)),
            ("Assembly Gamma", "Preventive", "Line balancing review and sensor cleanup.", 30, Decimal("2600.00"), today - timedelta(days=1)),
        ]

        for (
            machine_name,
            maintenance_type,
            description,
            downtime,
            cost,
            maintenance_date,
        ) in definitions:
            machine = machines[machine_name]
            MaintenanceLog.objects.update_or_create(
                organization=user.organization,
                machine=machine,
                maintenance_type=maintenance_type,
                maintenance_date=maintenance_date,
                defaults={
                    "description": description,
                    "downtime_minutes": downtime,
                    "cost": cost,
                },
            )
