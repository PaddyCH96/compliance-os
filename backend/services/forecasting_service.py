import logging
import math
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import extract, func
import models

logger = logging.getLogger(__name__)

FORECAST_TYPES = ["gst_liability", "revenue", "expense", "cashflow_risk"]


def compute_forecasts(db: Session, org_id: str) -> dict:
    results = {}
    for ftype in FORECAST_TYPES:
        results[ftype] = _forecast(db, org_id, ftype)
    return results


def get_forecast_history(db: Session, org_id: str, forecast_type: str, months: int = 6) -> list[dict]:
    forecasts = (
        db.query(models.Forecast)
        .filter(
            models.Forecast.org_id == org_id,
            models.Forecast.forecast_type == forecast_type,
        )
        .order_by(models.Forecast.month.desc())
        .limit(months)
        .all()
    )
    return [
        {
            "month": f.month,
            "predicted": f.predicted_value,
            "actual": f.actual_value,
            "lower": f.confidence_interval_lower,
            "upper": f.confidence_interval_upper,
        }
        for f in reversed(forecasts)
    ]


def _forecast(db: Session, org_id: str, forecast_type: str) -> dict:
    monthly_data = _get_monthly_data(db, org_id, forecast_type)
    if len(monthly_data) < 2:
        return {
            "forecast_type": forecast_type,
            "status": "insufficient_data",
            "message": "Need at least 2 months of data for forecasting",
            "current_value": monthly_data[-1]["value"] if monthly_data else 0,
        }

    values = [m["value"] for m in monthly_data]
    months = [m["month"] for m in monthly_data]

    forecast_value, lower, upper = _simple_forecast(values)

    next_month = _next_month_str(months[-1])

    now = datetime.now(timezone.utc)
    actual = db.query(models.Forecast).filter(
        models.Forecast.org_id == org_id,
        models.Forecast.forecast_type == forecast_type,
        models.Forecast.month == next_month,
    ).first()

    if not actual:
        record = models.Forecast(
            org_id=org_id,
            forecast_type=forecast_type,
            month=next_month,
            predicted_value=round(forecast_value, 2),
            confidence_interval_lower=round(lower, 2),
            confidence_interval_upper=round(upper, 2),
        )
        db.add(record)
        db.commit()

    direction = "up" if forecast_value > values[-1] else "down" if forecast_value < values[-1] else "stable"
    change_pct = ((forecast_value - values[-1]) / max(abs(values[-1]), 0.01)) * 100 if values[-1] != 0 else 0

    return {
        "forecast_type": forecast_type,
        "current_value": round(values[-1], 2),
        "forecast_value": round(forecast_value, 2),
        "next_month": next_month,
        "direction": direction,
        "change_pct": round(change_pct, 1),
        "confidence_interval": {
            "lower": round(lower, 2),
            "upper": round(upper, 2),
        },
        "historical_data": monthly_data[-6:],
        "trend": _determine_trend(values),
    }


def _get_monthly_data(db: Session, org_id: str, forecast_type: str) -> list[dict]:
    now = datetime.now(timezone.utc)
    monthly = []

    for i in range(11, -1, -1):
        y = now.year
        m = now.month - i
        while m < 1:
            m += 12
            y -= 1
        while m > 12:
            m -= 12
            y += 1

        month_str = f"{y}-{m:02d}"

        if forecast_type == "gst_liability":
            value = _monthly_gst(db, org_id, y, m)
        elif forecast_type == "revenue":
            value = _monthly_revenue(db, org_id, y, m)
        elif forecast_type == "expense":
            value = _monthly_expense(db, org_id, y, m)
        elif forecast_type == "cashflow_risk":
            value = _monthly_cashflow_risk(db, org_id, y, m)
        else:
            value = 0

        monthly.append({"month": month_str, "value": value})

    return [m for m in monthly if m["value"] > 0]


def _monthly_gst(db: Session, org_id: str, year: int, month: int) -> float:
    result = db.query(func.sum(models.Transaction.gst_amount)).filter(
        models.Transaction.org_id == org_id,
        extract("year", models.Transaction.date) == year,
        extract("month", models.Transaction.date) == month,
    ).scalar()
    return result or 0.0


def _monthly_revenue(db: Session, org_id: str, year: int, month: int) -> float:
    result = db.query(func.sum(models.Transaction.total_amount)).filter(
        models.Transaction.org_id == org_id,
        models.Transaction.transaction_type == models.TransactionType.SALE,
        extract("year", models.Transaction.date) == year,
        extract("month", models.Transaction.date) == month,
    ).scalar()
    return result or 0.0


def _monthly_expense(db: Session, org_id: str, year: int, month: int) -> float:
    result = db.query(func.sum(models.Transaction.total_amount)).filter(
        models.Transaction.org_id == org_id,
        models.Transaction.transaction_type == models.TransactionType.EXPENSE,
        extract("year", models.Transaction.date) == year,
        extract("month", models.Transaction.date) == month,
    ).scalar()
    return abs(result) if result else 0.0


def _monthly_cashflow_risk(db: Session, org_id: str, year: int, month: int) -> float:
    expense = _monthly_expense(db, org_id, year, month)
    revenue = _monthly_revenue(db, org_id, year, month)
    if revenue == 0:
        return 100.0 if expense > 0 else 0.0
    ratio = expense / revenue
    return round(min(100, max(0, (ratio - 0.7) * 100)), 1)


def _simple_forecast(values: list) -> tuple:
    n = len(values)
    if n < 2:
        return values[0], values[0], values[0]

    x_vals = list(range(n))
    x_mean = sum(x_vals) / n
    y_mean = sum(values) / n

    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_vals, values))
    denominator = sum((x - x_mean) ** 2 for x in x_vals)

    if denominator == 0:
        slope = 0
    else:
        slope = numerator / denominator

    intercept = y_mean - slope * x_mean

    next_x = n
    forecast_value = intercept + slope * next_x
    forecast_value = max(0, forecast_value)

    residuals = [abs(y - (intercept + slope * x)) for x, y in zip(x_vals, values)]
    mae = sum(residuals) / n if residuals else 0

    std_dev = math.sqrt(sum(r ** 2 for r in residuals) / max(n - 1, 1)) if n > 1 else mae

    confidence_width = 1.96 * std_dev * math.sqrt(1 + 1 / n + (next_x - x_mean) ** 2 / denominator) if denominator > 0 else mae * 2

    return forecast_value, forecast_value - confidence_width, forecast_value + confidence_width


def _next_month_str(current: str) -> str:
    try:
        y, m = current.split("-")
        year, month = int(y), int(m)
        month += 1
        if month > 12:
            month = 1
            year += 1
        return f"{year}-{month:02d}"
    except (ValueError, AttributeError):
        now = datetime.now(timezone.utc)
        return f"{now.year}-{now.month:02d}"


def _determine_trend(values: list) -> str:
    if len(values) < 3:
        return "stable"
    recent = values[-3:]
    if recent[-1] > recent[0] * 1.1:
        return "increasing"
    if recent[-1] < recent[0] * 0.9:
        return "decreasing"
    return "stable"
