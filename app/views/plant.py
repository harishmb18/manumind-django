from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from app.forms import PlantForm
from app.models import Plant


def _form_error(form):
    for errors in form.errors.values():
        if errors:
            return errors[0]
    return None


@login_required
def list_plants(request):
    plants = Plant.objects.filter(
        organization=request.user.organization
    ).order_by("name")
    return render(request, "plants/list.html", {"plants": plants})


@login_required
def create_plant(request):
    form = PlantForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save_for_user(request.user)
        return redirect("plant:list_plants")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "plants/form.html",
        {"plant": form.instance, "error": error},
        status=400 if error else 200,
    )


@login_required
def edit_plant(request, plant_id):
    plant = get_object_or_404(
        Plant,
        pk=plant_id,
        organization=request.user.organization,
    )
    form = PlantForm(request.POST or None, instance=plant)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("plant:list_plants")

    error = _form_error(form) if request.method == "POST" else None
    return render(
        request,
        "plants/form.html",
        {"plant": form.instance, "error": error},
        status=400 if error else 200,
    )


@login_required
@require_POST
def delete_plant(request, plant_id):
    plant = get_object_or_404(
        Plant,
        pk=plant_id,
        organization=request.user.organization,
    )
    plant.delete()
    return redirect("plant:list_plants")


urlpatterns = [
    path("", list_plants, name="list_plants"),
    path("create/", create_plant, name="create_plant"),
    path("edit/<int:plant_id>/", edit_plant, name="edit_plant"),
    path("delete/<int:plant_id>/", delete_plant, name="delete_plant"),
]
