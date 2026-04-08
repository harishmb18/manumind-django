from django.contrib import admin

from app.models import (
    Alert,
    CostConfiguration,
    Machine,
    MachineDailyMetric,
    MachineRiskScore,
    MaintenanceLog,
    Organization,
    Plant,
    ProductionLog,
    Role,
    Shift,
    User,
)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "industry_type", "created_at")
    search_fields = ("name", "industry_type")


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "full_name", "organization", "is_active")
    search_fields = ("email", "full_name", "organization__name")
    list_filter = ("is_active", "organization")


@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "location", "is_active")
    search_fields = ("name", "location", "organization__name")
    list_filter = ("is_active", "organization")


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "plant", "machine_type", "status", "is_active")
    search_fields = ("name", "machine_type", "plant__name")
    list_filter = ("organization", "status", "is_active")


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ("shift_name", "organization", "plant", "start_time", "end_time")
    search_fields = ("shift_name", "plant__name")
    list_filter = ("organization",)


@admin.register(ProductionLog)
class ProductionLogAdmin(admin.ModelAdmin):
    list_display = (
        "production_date",
        "organization",
        "plant",
        "machine",
        "shift",
        "units_produced",
        "downtime_minutes",
    )
    list_filter = ("organization", "production_date")
    search_fields = ("machine__name", "plant__name", "shift__shift_name")


@admin.register(MaintenanceLog)
class MaintenanceLogAdmin(admin.ModelAdmin):
    list_display = (
        "maintenance_date",
        "organization",
        "machine",
        "maintenance_type",
        "cost",
        "downtime_minutes",
    )
    list_filter = ("organization", "maintenance_type", "maintenance_date")
    search_fields = ("machine__name", "description")


@admin.register(MachineDailyMetric)
class MachineDailyMetricAdmin(admin.ModelAdmin):
    list_display = ("metric_date", "organization", "machine", "availability", "performance", "oee")
    list_filter = ("organization", "metric_date")
    search_fields = ("machine__name",)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("created_at", "organization", "machine", "alert_type", "severity", "is_resolved")
    list_filter = ("organization", "severity", "is_resolved")
    search_fields = ("machine__name", "alert_type", "message")


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("role_name", "organization", "created_at")
    list_filter = ("organization",)
    search_fields = ("role_name",)


@admin.register(CostConfiguration)
class CostConfigurationAdmin(admin.ModelAdmin):
    list_display = ("organization", "energy_cost_per_unit", "labor_cost_per_hour", "created_at")


@admin.register(MachineRiskScore)
class MachineRiskScoreAdmin(admin.ModelAdmin):
    list_display = ("organization", "machine", "risk_score", "calculated_at")
    list_filter = ("organization",)
    search_fields = ("machine__name",)
