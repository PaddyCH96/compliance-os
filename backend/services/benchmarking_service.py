import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
import models

logger = logging.getLogger(__name__)


def compute_benchmarks(db: Session) -> dict:
    _compute_risk_benchmarks(db)
    _compute_filing_benchmarks(db)
    _compute_anomaly_benchmarks(db)
    return {"status": "benchmarks_computed"}


def get_benchmarks(db: Session, benchmark_type: str) -> list[dict]:
    benchmarks = db.query(models.IndustryBenchmark).filter(
        models.IndustryBenchmark.benchmark_type == benchmark_type,
    ).order_by(models.IndustryBenchmark.period.desc()).limit(12).all()

    return [
        {
            "type": b.benchmark_type,
            "sector": b.sector,
            "period": b.period,
            "average": b.average_score,
            "median": b.median_score,
            "sample_size": b.sample_size,
            "p25": b.percentile_25,
            "p75": b.percentile_75,
        }
        for b in benchmarks
    ]


def get_org_benchmark_comparison(db: Session, org_id: str, benchmark_type: str) -> dict:
    latest = db.query(models.IndustryBenchmark).filter(
        models.IndustryBenchmark.benchmark_type == benchmark_type,
    ).order_by(models.IndustryBenchmark.period.desc()).first()

    org_score = None
    if benchmark_type == "risk_score":
        score = db.query(models.RiskScore).filter(
            models.RiskScore.org_id == org_id,
        ).order_by(models.RiskScore.created_at.desc()).first()
        org_score = score.overall_score if score else None
    elif benchmark_type == "filing_readiness":
        readiness = db.query(models.FilingReadiness).filter(
            models.FilingReadiness.org_id == org_id,
        ).order_by(models.FilingReadiness.created_at.desc()).first()
        org_score = readiness.overall_score if readiness else None

    if not latest or org_score is None:
        return {"error": "Insufficient data for comparison"}

    comparison = org_score - latest.average_score if latest.average_score else 0
    return {
        "benchmark_type": benchmark_type,
        "period": latest.period,
        "your_score": org_score,
        "industry_average": latest.average_score,
        "industry_median": latest.median_score,
        "percentile_25": latest.percentile_25,
        "percentile_75": latest.percentile_75,
        "comparison": "above_average" if comparison > 5 else "below_average" if comparison < -5 else "at_average",
        "difference": round(comparison, 1),
        "sample_size": latest.sample_size,
    }


def _compute_risk_benchmarks(db: Session):
    scores = db.query(models.RiskScore).all()
    if not scores:
        return

    by_period = {}
    for s in scores:
        by_period.setdefault(s.month, []).append(s.overall_score)

    for period, values in by_period.items():
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        avg = sum(sorted_vals) / n
        median = sorted_vals[n // 2] if n % 2 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
        p25 = sorted_vals[n // 4] if n >= 4 else sorted_vals[0]
        p75 = sorted_vals[3 * n // 4] if n >= 4 else sorted_vals[-1]

        existing = db.query(models.IndustryBenchmark).filter(
            models.IndustryBenchmark.benchmark_type == "risk_score",
            models.IndustryBenchmark.period == period,
        ).first()

        if existing:
            existing.average_score = round(avg, 1)
            existing.median_score = round(median, 1)
            existing.sample_size = n
            existing.percentile_25 = round(p25, 1)
            existing.percentile_75 = round(p75, 1)
        else:
            bench = models.IndustryBenchmark(
                benchmark_type="risk_score",
                period=period,
                average_score=round(avg, 1),
                median_score=round(median, 1),
                sample_size=n,
                percentile_25=round(p25, 1),
                percentile_75=round(p75, 1),
            )
            db.add(bench)
    db.commit()


def _compute_filing_benchmarks(db: Session):
    scores = db.query(models.FilingReadiness).all()
    if not scores:
        return

    by_period = {}
    for s in scores:
        by_period.setdefault(s.month, []).append(s.overall_score)

    for period, values in by_period.items():
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        avg = sum(sorted_vals) / n
        median = sorted_vals[n // 2] if n % 2 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
        p25 = sorted_vals[n // 4] if n >= 4 else sorted_vals[0]
        p75 = sorted_vals[3 * n // 4] if n >= 4 else sorted_vals[-1]

        existing = db.query(models.IndustryBenchmark).filter(
            models.IndustryBenchmark.benchmark_type == "filing_readiness",
            models.IndustryBenchmark.period == period,
        ).first()

        if existing:
            existing.average_score = round(avg, 1)
            existing.median_score = round(median, 1)
            existing.sample_size = n
            existing.percentile_25 = round(p25, 1)
            existing.percentile_75 = round(p75, 1)
        else:
            bench = models.IndustryBenchmark(
                benchmark_type="filing_readiness",
                period=period,
                average_score=round(avg, 1),
                median_score=round(median, 1),
                sample_size=n,
                percentile_25=round(p25, 1),
                percentile_75=round(p75, 1),
            )
            db.add(bench)
    db.commit()


def _compute_anomaly_benchmarks(db: Session):
    orgs = db.query(models.RiskScore.org_id).distinct().all()
    if not orgs:
        return

    anomalies = db.query(models.Anomaly).all()
    if not anomalies:
        return

    total_anomalies = len(anomalies)
    total_orgs = len(orgs)
    avg_per_org = total_anomalies / max(total_orgs, 1)

    existing = db.query(models.IndustryBenchmark).filter(
        models.IndustryBenchmark.benchmark_type == "anomaly_rate",
    ).first()

    if existing:
        existing.average_score = round(avg_per_org, 1)
        existing.sample_size = total_orgs
    else:
        bench = models.IndustryBenchmark(
            benchmark_type="anomaly_rate",
            period=datetime.now(timezone.utc).strftime("%Y-%m"),
            average_score=round(avg_per_org, 1),
            median_score=round(avg_per_org, 1),
            sample_size=total_orgs,
        )
        db.add(bench)
    db.commit()
