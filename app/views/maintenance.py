from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from app.forms import MaintenanceLogForm
from app.models import MaintenanceLog


def _form_error(form):
    for errors in form.errors.values():
        if errors:
            return errors[0]
    return None


@login_required
def list_maintenance(request):
    records = (
        MaintenanceLog.objects.filter(organization=request.user.organization)
        .select_related("machine")
        .order_by("-maintenance_date", "-id")
    )
    return render(request, "maintenance/list.html", {"records": records})


@login_required
def create_maintenance(request):
    form = MaintenanceLogForm(
        request.POST or None,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save_for_user(request.user)
        return redirect("maintenance:list_maintenance")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "maintenance/form.html",
        {
            "maintenance": form.instance,
            "machines": form.fields["machine"].queryset,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
def edit_maintenance(request, maintenance_id):
    maintenance = get_object_or_404(
        MaintenanceLog,
        pk=maintenance_id,
        organization=request.user.organization,
    )
    form = MaintenanceLogForm(
        request.POST or None,
        instance=maintenance,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("maintenance:list_maintenance")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "maintenance/form.html",
        {
            "maintenance": form.instance,
            "machines": form.fields["machine"].queryset,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
@require_POST
def delete_maintenance(request, maintenance_id):
    maintenance = get_object_or_404(
        MaintenanceLog,
        pk=maintenance_id,
        organization=request.user.organization,
    )
    maintenance.delete()
    return redirect("maintenance:list_maintenance")


urlpatterns = [
    path("", list_maintenance, name="list_maintenance"),
    path("create/", create_maintenance, name="create_maintenance"),
    path("edit/<int:maintenance_id>/", edit_maintenance, name="edit_maintenance"),
    path("delete/<int:maintenance_id>/", delete_maintenance, name="delete_maintenance"),
]
