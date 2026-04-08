from django import forms
from django.contrib.auth import authenticate
from django.db import transaction

from app.analytics.alert_engine import evaluate_machine_alerts
from app.analytics.kpi_engine import calculate_oee, calculate_shift_minutes, quantize_kpi
from app.models import (
    Alert,
    Machine,
    MachineDailyMetric,
    MaintenanceLog,
    Organization,
    Plant,
    ProductionLog,
    Shift,
    User,
)


class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")
        if email and password:
            self.user_cache = authenticate(
                self.request,
                email=email,
                password=password,
            )
            if self.user_cache is None:
                raise forms.ValidationError("Invalid credentials.")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class RegistrationForm(forms.Form):
    organization_name = forms.CharField(max_length=255)
    industry = forms.CharField(max_length=255)
    full_name = forms.CharField(max_length=255)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    @transaction.atomic
    def save(self):
        organization = Organization.objects.create(
            name=self.cleaned_data["organization_name"].strip(),
            industry_type=self.cleaned_data["industry"].strip(),
        )
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            full_name=self.cleaned_data["full_name"].strip(),
            organization=organization,
        )


class PlantForm(forms.ModelForm):
    class Meta:
        model = Plant
        fields = ["name", "location"]

    def save_for_user(self, user):
        plant = self.save(commit=False)
        plant.organization = user.organization
        plant.save()
        return plant


class MachineForm(forms.ModelForm):
    class Meta:
        model = Machine
        fields = ["name", "plant", "machine_type", "cost_per_hour"]

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        if organization is not None:
            self.fields["plant"].queryset = Plant.objects.filter(
                organization=organization,
                is_active=True,
            ).order_by("name")

    def save_for_user(self, user):
        machine = self.save(commit=False)
        machine.organization = user.organization
        machine.save()
        return machine


class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ["shift_name", "plant", "start_time", "end_time"]

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        if organization is not None:
            self.fields["plant"].queryset = Plant.objects.filter(
                organization=organization,
                is_active=True,
            ).order_by("name")

    def save_for_user(self, user):
        shift = self.save(commit=False)
        shift.organization = user.organization
        shift.save()
        return shift


class ProductionLogForm(forms.ModelForm):
    class Meta:
        model = ProductionLog
        fields = [
            "machine",
            "shift",
            "production_date",
            "units_produced",
            "downtime_minutes",
            "energy_consumed",
        ]

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        if organization is not None:
            self.fields["machine"].queryset = Machine.objects.filter(
                organization=organization,
                is_active=True,
            ).select_related("plant")
            self.fields["shift"].queryset = Shift.objects.filter(
                organization=organization
            ).select_related("plant")

    @transaction.atomic
    def save_for_user(self, user):
        production_log = self.save(commit=False)
        production_log.organization = user.organization
        production_log.plant = production_log.machine.plant
        production_log.planned_units = production_log.units_produced or 0
        production_log.save()

        planned_minutes = calculate_shift_minutes(
            production_log.shift.start_time,
            production_log.shift.end_time,
        )
        availability, performance, quality, oee = calculate_oee(
            planned_minutes,
            production_log.downtime_minutes or 0,
            production_log.units_produced or 0,
            production_log.planned_units or 0,
        )

        MachineDailyMetric.objects.update_or_create(
            organization=user.organization,
            machine=production_log.machine,
            metric_date=production_log.production_date,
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
                machine=production_log.machine,
                alert_type=alert["type"],
                is_resolved=False,
                defaults={
                    "message": alert["message"],
                    "severity": alert["severity"],
                },
            )

        return production_log


class MaintenanceLogForm(forms.ModelForm):
    class Meta:
        model = MaintenanceLog
        fields = [
            "machine",
            "maintenance_type",
            "description",
            "downtime_minutes",
            "cost",
            "maintenance_date",
        ]

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        if organization is not None:
            self.fields["machine"].queryset = Machine.objects.filter(
                organization=organization,
                is_active=True,
            ).order_by("name")

    def save_for_user(self, user):
        maintenance = self.save(commit=False)
        maintenance.organization = user.organization
        maintenance.save()
        return maintenance
