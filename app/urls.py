from django.urls import include, path


urlpatterns = [
    path("", include(("app.views.auth", "auth"), namespace="auth")),
    path("", include(("app.views.about", "about"), namespace="about")),
    path("", include(("app.views.dashboard", "dashboard"), namespace="dashboard")),
    path("plants/", include(("app.views.plant", "plant"), namespace="plant")),
    path("machines/", include(("app.views.machine", "machine"), namespace="machine")),
    path("shifts/", include(("app.views.shift", "shift"), namespace="shift")),
    path("production/", include(("app.views.production", "production"), namespace="production")),
    path("maintenance/", include(("app.views.maintenance", "maintenance"), namespace="maintenance")),
]
