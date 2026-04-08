from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from app.forms import MachineForm
from app.models import Machine


def _form_error(form):
    for errors in form.errors.values():
        if errors:
            return errors[0]
    return None


@login_required
def list_machines(request):
    machines = (
        Machine.objects.filter(
            organization=request.user.organization,
            is_active=True,
        )
        .select_related("plant")
        .order_by("name")
    )
    return render(request, "machines/list.html", {"machines": machines})


@login_required
def create_machine(request):
    form = MachineForm(
        request.POST or None,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save_for_user(request.user)
        return redirect("machine:list_machines")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "machines/form.html",
        {
            "machine": form.instance,
            "plants": form.fields["plant"].queryset,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
def edit_machine(request, machine_id):
    machine = get_object_or_404(
        Machine,
        pk=machine_id,
        organization=request.user.organization,
    )
    form = MachineForm(
        request.POST or None,
        instance=machine,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("machine:list_machines")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "machines/form.html",
        {
            "machine": form.instance,
            "plants": form.fields["plant"].queryset,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
@require_POST
def delete_machine(request, machine_id):
    machine = get_object_or_404(
        Machine,
        pk=machine_id,
        organization=request.user.organization,
    )
    machine.is_active = False
    machine.save(update_fields=["is_active"])
    return redirect("machine:list_machines")


urlpatterns = [
    path("", list_machines, name="list_machines"),
    path("create/", create_machine, name="create_machine"),
    path("edit/<int:machine_id>/", edit_machine, name="edit_machine"),
    path("delete/<int:machine_id>/", delete_machine, name="delete_machine"),
]
