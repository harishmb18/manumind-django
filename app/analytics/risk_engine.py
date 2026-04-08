from datetime import datetime, timedelta
from django.db.models import Sum

from app.models import Alert, Machine, MachineDailyMetric, ProductionLog

def calculate_machine_risks(organization_id):
    machines = Machine.objects.filter(
        organization_id=organization_id,
        is_active=True,
    ).order_by("name")
    results = []
    last_week = (datetime.now() - timedelta(days=7)).date()

    for machine in machines:
        metric = (
            MachineDailyMetric.objects.filter(
                organization_id=organization_id,
                machine=machine,
            )
            .order_by("-metric_date", "-id")
            .first()
        )

        if not metric:
            continue

        availability = float(metric.availability or 0)
        performance = float(metric.performance or 0)
        oee = float(metric.oee or 0)
        downtime = float(
            ProductionLog.objects.filter(
                organization_id=organization_id,
                machine=machine,
                production_date__gte=last_week,
            ).aggregate(total_downtime=Sum("downtime_minutes"))["total_downtime"]
            or 0
        )
        alert_count = Alert.objects.filter(
            organization_id=organization_id,
            machine=machine,
            is_resolved=False,
        ).count()

        # Risk calculation
        risk_score = (
            (100 - oee*100)*0.4 +
            (100 - availability*100)*0.3 +
            (alert_count * 5) +
            (downtime / 10)
        )

        risk_score = max(0, min(100, round(risk_score, 2)))

        if risk_score >= 70:
            level = "HIGH"
        elif risk_score >= 40:
            level = "MEDIUM"
        else:
            level = "LOW"

        results.append({
            "machine_id": machine.id,
            "machine_name": machine.name,
            "risk_score": risk_score,
            "risk_level": level,
            "oee": round(oee*100, 2),
            "availability": round(availability*100, 2),
            "alert_count": alert_count,
            "downtime": downtime
        })

    # Sort descending risk
    results.sort(key=lambda x: x["risk_score"], reverse=True)

    return results
