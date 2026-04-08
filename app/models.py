import bcrypt
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone


class Organization(models.Model):
    name = models.CharField(max_length=255)
    industry_type = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "organizations"
        managed = False
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address.")

        user = self.model(email=self.normalize_email(email), **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        if "organization" not in extra_fields:
            raise ValueError("Superusers require an organization.")
        extra_fields.setdefault("is_active", True)
        return self.create_user(email=email, password=password, **extra_fields)


class User(AbstractBaseUser):
    last_login = None
    password = models.TextField(db_column="password_hash")
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="users",
    )
    full_name = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        db_table = "users"
        managed = False
        ordering = ["email"]

    def __str__(self):
        return self.full_name or self.email

    def _role_names(self):
        return {
            user_role.role.role_name.lower()
            for user_role in self.user_roles.select_related("role").all()
        }

    @property
    def is_staff(self):
        if not self.is_active:
            return False
        role_names = self._role_names()
        if not role_names:
            return True
        return bool(role_names.intersection({"admin", "administrator", "owner"}))

    @property
    def is_superuser(self):
        return self.is_staff

    def has_perm(self, perm, obj=None):
        return self.is_staff

    def has_module_perms(self, app_label):
        return self.is_staff

    def get_full_name(self):
        return self.full_name or self.email

    def get_short_name(self):
        return (self.full_name or self.email).split(" ")[0]

    def check_password(self, raw_password):
        encoded = self.password or ""
        if encoded.startswith(("$2a$", "$2b$", "$2y$")):
            try:
                valid = bcrypt.checkpw(raw_password.encode(), encoded.encode())
            except ValueError:
                return False
            if valid:
                self.set_password(raw_password)
                self.save(update_fields=["password"])
            return valid
        return super().check_password(raw_password)


class Plant(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="plants",
    )
    name = models.CharField(max_length=255)
    location = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "plants"
        managed = False
        ordering = ["name"]

    def __str__(self):
        return self.name


class Machine(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="machines",
    )
    plant = models.ForeignKey(
        Plant,
        db_column="plant_id",
        on_delete=models.CASCADE,
        related_name="machines",
    )
    name = models.CharField(max_length=255)
    machine_type = models.CharField(max_length=255, blank=True, null=True)
    cost_per_hour = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=50, default="ACTIVE", blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "machines"
        managed = False
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def plant_name(self):
        return self.plant.name


class Shift(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="shifts",
    )
    plant = models.ForeignKey(
        Plant,
        db_column="plant_id",
        on_delete=models.CASCADE,
        related_name="shifts",
    )
    shift_name = models.CharField(max_length=100, blank=True, null=True)
    start_time = models.TimeField(blank=True, null=True)
    end_time = models.TimeField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "shifts"
        managed = False
        ordering = ["shift_name", "id"]

    def __str__(self):
        return self.shift_name or f"Shift {self.pk}"

    @property
    def plant_name(self):
        return self.plant.name


class ProductionLog(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="production_logs",
    )
    plant = models.ForeignKey(
        Plant,
        db_column="plant_id",
        on_delete=models.CASCADE,
        related_name="production_logs",
    )
    machine = models.ForeignKey(
        Machine,
        db_column="machine_id",
        on_delete=models.CASCADE,
        related_name="production_logs",
    )
    shift = models.ForeignKey(
        Shift,
        db_column="shift_id",
        on_delete=models.CASCADE,
        related_name="production_logs",
    )
    production_date = models.DateField()
    units_produced = models.IntegerField(default=0, blank=True, null=True)
    planned_units = models.IntegerField(default=0, blank=True, null=True)
    downtime_minutes = models.IntegerField(default=0, blank=True, null=True)
    energy_consumed = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, blank=True, null=True
    )
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "production_logs"
        managed = False
        ordering = ["-production_date", "-id"]

    def __str__(self):
        return f"{self.machine.name} - {self.production_date}"

    @property
    def machine_name(self):
        return self.machine.name

    @property
    def shift_name(self):
        return self.shift.shift_name

    @property
    def plant_name(self):
        return self.plant.name


class MaintenanceLog(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="maintenance_logs",
    )
    machine = models.ForeignKey(
        Machine,
        db_column="machine_id",
        on_delete=models.CASCADE,
        related_name="maintenance_logs",
    )
    maintenance_type = models.CharField(max_length=100, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    downtime_minutes = models.IntegerField(default=0, blank=True, null=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    maintenance_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "maintenance_logs"
        managed = False
        ordering = ["-maintenance_date", "-id"]

    def __str__(self):
        return f"{self.machine.name} - {self.maintenance_type or 'Maintenance'}"

    @property
    def machine_name(self):
        return self.machine.name


class MachineDailyMetric(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="daily_metrics",
    )
    machine = models.ForeignKey(
        Machine,
        db_column="machine_id",
        on_delete=models.CASCADE,
        related_name="daily_metrics",
    )
    metric_date = models.DateField()
    availability = models.DecimalField(
        max_digits=5, decimal_places=4, blank=True, null=True
    )
    performance = models.DecimalField(
        max_digits=5, decimal_places=4, blank=True, null=True
    )
    quality = models.DecimalField(max_digits=5, decimal_places=4, blank=True, null=True)
    oee = models.DecimalField(max_digits=5, decimal_places=4, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "machine_daily_metrics"
        managed = False
        ordering = ["-metric_date", "-id"]


class Alert(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    machine = models.ForeignKey(
        Machine,
        db_column="machine_id",
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    alert_type = models.CharField(max_length=100, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    severity = models.CharField(max_length=50, blank=True, null=True)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "alerts"
        managed = False
        ordering = ["-created_at", "-id"]


class Role(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="roles",
    )
    role_name = models.CharField(max_length=100)
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "roles"
        managed = False
        ordering = ["role_name"]

    def __str__(self):
        return self.role_name


class AppPermission(models.Model):
    permission_name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "permissions"
        managed = False
        ordering = ["permission_name"]

    def __str__(self):
        return self.permission_name


class RolePermission(models.Model):
    role = models.ForeignKey(
        Role,
        db_column="role_id",
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )
    permission = models.ForeignKey(
        AppPermission,
        db_column="permission_id",
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )

    class Meta:
        db_table = "role_permissions"
        managed = False


class UserRole(models.Model):
    user = models.ForeignKey(
        User,
        db_column="user_id",
        on_delete=models.CASCADE,
        related_name="user_roles",
    )
    role = models.ForeignKey(
        Role,
        db_column="role_id",
        on_delete=models.CASCADE,
        related_name="user_roles",
    )

    class Meta:
        db_table = "user_roles"
        managed = False


class CostConfiguration(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="cost_configurations",
    )
    energy_cost_per_unit = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, blank=True, null=True
    )
    labor_cost_per_hour = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, blank=True, null=True
    )
    created_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "cost_configurations"
        managed = False


class MachineRiskScore(models.Model):
    organization = models.ForeignKey(
        Organization,
        db_column="organization_id",
        on_delete=models.CASCADE,
        related_name="machine_risk_scores",
    )
    machine = models.ForeignKey(
        Machine,
        db_column="machine_id",
        on_delete=models.CASCADE,
        related_name="risk_scores",
    )
    risk_score = models.IntegerField(blank=True, null=True)
    calculated_at = models.DateTimeField(default=timezone.now, blank=True, null=True)

    class Meta:
        db_table = "machine_risk_scores"
        managed = False
