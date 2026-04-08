from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP


def calculate_shift_minutes(start_time, end_time):

    # Convert to string safely
    start_str = str(start_time)
    end_str = str(end_time)

    # Remove microseconds if exist
    if "." in start_str:
        start_str = start_str.split(".")[0]
    if "." in end_str:
        end_str = end_str.split(".")[0]

    fmt = "%H:%M:%S"

    start_dt = datetime.strptime(start_str, fmt)
    end_dt = datetime.strptime(end_str, fmt)

    if end_dt < start_dt:
        end_dt += timedelta(days=1)

    duration = end_dt - start_dt

    return duration.total_seconds() / 60


def calculate_oee(planned_minutes, downtime_minutes,
                  units_produced, planned_units):

    if planned_minutes <= 0:
        return 0, 0, 0, 0

    availability = (planned_minutes - float(downtime_minutes)) / planned_minutes

    performance = 0
    if float(planned_units) > 0:
        performance = float(units_produced) / float(planned_units)

    quality = 1

    # Clamp values safely between 0 and 1
    availability = max(0, min(1, availability))
    performance = max(0, min(1, performance))

    oee = availability * performance * quality
    oee = max(0, min(1, oee))

    return availability, performance, quality, oee


def quantize_kpi(value):
    return Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
