from django.apps import AppConfig


class ManuMindAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app"

    def ready(self):
        from django.contrib.auth.models import update_last_login
        from django.contrib.auth.signals import user_logged_in

        # The legacy users table has no last_login column, so we disable the
        # default updater to keep Django auth working with the existing schema.
        user_logged_in.disconnect(update_last_login, dispatch_uid="update_last_login")
