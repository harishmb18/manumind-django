from datetime import datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.shortcuts import render
from django.urls import path

from app.analytics.risk_engine import calculate_machine_risks
from app.models import Alert, Machine, MachineDailyMetric, Plant


# ===============================
# DASHBOARD HOME
# ===============================
@login_required
def home(request):
    organization_id = request.user.organization_id

    machine_count = Machine.objects.filter(
        organization_id=organization_id,
        is_active=True,
    ).count()
    plant_count = Plant.objects.filter(organization_id=organization_id).count()
    alert_count = Alert.objects.filter(
        organization_id=organization_id,
        is_resolved=False,
    ).count()
    risks = calculate_machine_risks(organization_id)
    top_risks = risks[:3]

    high_count = len([r for r in risks if r["risk_level"] == "HIGH"])
    medium_count = len([r for r in risks if r["risk_level"] == "MEDIUM"])
    low_count = len([r for r in risks if r["risk_level"] == "LOW"])

    last_week = datetime.now() - timedelta(days=7)
    trend_data = (
        MachineDailyMetric.objects.filter(
            organization_id=organization_id,
            metric_date__gte=last_week.date(),
        )
        .values("metric_date")
        .annotate(avg_oee=Avg("oee"))
        .order_by("metric_date")
    )
    trend_labels = [row["metric_date"].strftime("%Y-%m-%d") for row in trend_data]
    trend_values = [round(float(row["avg_oee"] or 0) * 100, 2) for row in trend_data]

    return render(
        request,
        "dashboard.html",
        {
            "machine_count": machine_count,
            "plant_count": plant_count,
            "alert_count": alert_count,
            "top_risks": top_risks,
            "high_count": high_count,
            "medium_count": medium_count,
            "low_count": low_count,
            "trend_labels": trend_labels,
            "trend_values": trend_values,
        },
    )


# ===============================
# EXECUTIVE PANEL
# ===============================
@login_required
def executive_panel(request):
    organization_id = request.user.organization_id

    risks = calculate_machine_risks(organization_id)

    top_critical = risks[:3]
    total_high = len([r for r in risks if r["risk_level"] == "HIGH"])
    total_medium = len([r for r in risks if r["risk_level"] == "MEDIUM"])

    return render(
        request,
        "executive.html",
        {
            "risks": risks,
            "top_critical": top_critical,
            "total_high": total_high,
            "total_medium": total_medium,
        },
    )


urlpatterns = [
    path("", home, name="home"),
    path("executive/", executive_panel, name="executive_panel"),
]
