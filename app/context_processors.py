import random
from datetime import datetime


def global_context(request):
    user_name = ""
    if getattr(request, "user", None) and request.user.is_authenticated:
        user_name = request.user.get_full_name()

    return {
        "now": datetime.now(),
        "live_load": random.randint(40, 95),
        "system_health": random.randint(72, 99),
        "current_user_name": user_name,
    }
