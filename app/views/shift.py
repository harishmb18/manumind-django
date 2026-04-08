from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from app.forms import ShiftForm
from app.models import Shift


def _form_error(form):
    for errors in form.errors.values():
        if errors:
            return errors[0]
    return None


@login_required
def list_shifts(request):
    shifts = (
        Shift.objects.filter(organization=request.user.organization)
        .select_related("plant")
        .order_by("shift_name", "id")
    )
    return render(request, "shifts/list.html", {"shifts": shifts})


@login_required
def create_shift(request):
    form = ShiftForm(
        request.POST or None,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save_for_user(request.user)
        return redirect("shift:list_shifts")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "shifts/form.html",
        {
            "shift": form.instance,
            "plants": form.fields["plant"].queryset,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
def edit_shift(request, shift_id):
    shift = get_object_or_404(
        Shift,
        pk=shift_id,
        organization=request.user.organization,
    )
    form = ShiftForm(
        request.POST or None,
        instance=shift,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("shift:list_shifts")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "shifts/form.html",
        {
            "shift": form.instance,
            "plants": form.fields["plant"].queryset,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
@require_POST
def delete_shift(request, shift_id):
    shift = get_object_or_404(
        Shift,
        pk=shift_id,
        organization=request.user.organization,
    )
    shift.delete()
    return redirect("shift:list_shifts")


urlpatterns = [
    path("", list_shifts, name="list_shifts"),
    path("create/", create_shift, name="create_shift"),
    path("edit/<int:shift_id>/", edit_shift, name="edit_shift"),
    path("delete/<int:shift_id>/", delete_shift, name="delete_shift"),
]
