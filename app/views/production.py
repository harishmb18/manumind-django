from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from app.forms import ProductionLogForm
from app.models import ProductionLog


def _form_error(form):
    for errors in form.errors.values():
        if errors:
            return errors[0]
    return None


@login_required
def list_logs(request):
    logs = (
        ProductionLog.objects.filter(organization=request.user.organization)
        .select_related("machine", "shift", "plant")
        .order_by("-production_date", "-id")
    )
    return render(request, "production/list.html", {"logs": logs})


@login_required
def create_log(request):
    form = ProductionLogForm(
        request.POST or None,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save_for_user(request.user)
        return redirect("production:list_logs")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "production/form.html",
        {
            "machines": form.fields["machine"].queryset,
            "shifts": form.fields["shift"].queryset,
            "log": form.instance,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
def edit_log(request, log_id):
    log = get_object_or_404(
        ProductionLog,
        pk=log_id,
        organization=request.user.organization,
    )
    form = ProductionLogForm(
        request.POST or None,
        instance=log,
        organization=request.user.organization,
    )
    if request.method == "POST" and form.is_valid():
        form.save_for_user(request.user)
        return redirect("production:list_logs")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "production/form.html",
        {
            "machines": form.fields["machine"].queryset,
            "shifts": form.fields["shift"].queryset,
            "log": form.instance,
            "error": error,
        },
        status=400 if error else 200,
    )


@login_required
@require_POST
def delete_log(request, log_id):
    log = get_object_or_404(
        ProductionLog,
        pk=log_id,
        organization=request.user.organization,
    )
    log.delete()
    return redirect("production:list_logs")


urlpatterns = [
    path("", list_logs, name="list_logs"),
    path("create/", create_log, name="create_log"),
    path("edit/<int:log_id>/", edit_log, name="edit_log"),
    path("delete/<int:log_id>/", delete_log, name="delete_log"),
]
