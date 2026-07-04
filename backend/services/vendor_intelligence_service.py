import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import extract
import models

logger = logging.getLogger(__name__)


def compute_vendor_profiles(db: Session, org_id: str) -> list[dict]:
    vendors = (
        db.query(
            models.Transaction.vendor_name,
            models.Transaction.gstin,
            func.count(models.Transaction.id).label("tx_count"),
            func.sum(models.Transaction.total_amount).label("total_amount"),
            func.min(models.Transaction.date).label("first_seen"),
            func.max(models.Transaction.date).label("last_seen"),
        )
        .filter(
            models.Transaction.org_id == org_id,
            models.Transaction.vendor_name.isnot(None),
            models.Transaction.vendor_name != "",
        )
        .group_by(models.Transaction.vendor_name, models.Transaction.gstin)
        .all()
    )

    profiles = []
    for v in vendors:
        anomaly_count = db.query(models.Anomaly).join(
            models.Transaction,
            models.Anomaly.transaction_id == models.Transaction.id,
        ).filter(
            models.Transaction.org_id == org_id,
            models.Transaction.vendor_name == v.vendor_name,
            models.Anomaly.resolved == False,
        ).count()

        reliability = _compute_reliability(v.tx_count, anomaly_count, v.total_amount)
        filing_consistency = _compute_filing_consistency(
            db, org_id, v.vendor_name
        )
        risk_level = _risk_level(reliability, anomaly_count)

        profiles.append({
            "vendor_name": v.vendor_name,
            "gstin": v.gstin,
            "total_transactions": v.tx_count,
            "total_amount": round(v.total_amount or 0, 2),
            "first_seen": v.first_seen.isoformat() if v.first_seen else None,
            "last_seen": v.last_seen.isoformat() if v.last_seen else None,
            "reliability_score": round(reliability, 1),
            "anomaly_count": anomaly_count,
            "filing_consistency_score": round(filing_consistency, 1),
            "risk_level": risk_level,
        })

        _upsert_vendor_profile(db, org_id, v.vendor_name, v.gstin,
                               v.tx_count, v.total_amount, v.first_seen, v.last_seen,
                               reliability, anomaly_count, filing_consistency, risk_level)

    return profiles


def get_top_vendors(db: Session, org_id: str, limit: int = 10) -> list[dict]:
    profiles = compute_vendor_profiles(db, org_id)
    profiles.sort(key=lambda x: -x["total_amount"])
    return profiles[:limit]


def get_risky_vendors(db: Session, org_id: str, limit: int = 10) -> list[dict]:
    profiles = compute_vendor_profiles(db, org_id)
    risky = [p for p in profiles if p["risk_level"] in ("high", "critical")]
    risky.sort(key=lambda x: -x["anomaly_count"])
    return risky[:limit]


def get_vendor_trend(db: Session, org_id: str, vendor_name: str, months: int = 6) -> dict:
    now = datetime.now(timezone.utc)
    monthly_data = []
    for i in range(months - 1, -1, -1):
        y = now.year
        m = now.month - i
        while m < 1:
            m += 12
            y -= 1
        while m > 12:
            m -= 12
            y += 1

        txns = db.query(models.Transaction).filter(
            models.Transaction.org_id == org_id,
            models.Transaction.vendor_name == vendor_name,
            extract("year", models.Transaction.date) == y,
            extract("month", models.Transaction.date) == m,
        ).all()

        anom_count = db.query(models.Anomaly).join(
            models.Transaction
        ).filter(
            models.Transaction.org_id == org_id,
            models.Transaction.vendor_name == vendor_name,
            extract("year", models.Anomaly.created_at) == y,
            extract("month", models.Anomaly.created_at) == m,
        ).count()

        monthly_data.append({
            "month": f"{y}-{m:02d}",
            "transaction_count": len(txns),
            "total_amount": round(sum(abs(t.total_amount) for t in txns), 2),
            "anomaly_count": anom_count,
        })

    return {"vendor_name": vendor_name, "monthly_data": monthly_data}


def _compute_reliability(tx_count: int, anomaly_count: int, total_amount: float) -> float:
    if tx_count == 0:
        return 50.0
    base = 80.0
    anomaly_penalty = min(anomaly_count * 10, 50)
    volume_bonus = min(tx_count * 2, 10)
    score = base - anomaly_penalty + volume_bonus
    return max(0, min(100, score))


def _compute_filing_consistency(db: Session, org_id: str, vendor_name: str) -> float:
    txns = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        models.Transaction.vendor_name == vendor_name,
    ).all()

    if len(txns) < 2:
        return 50.0

    with_gstin = sum(1 for t in txns if t.gstin)
    gstin_rate = with_gstin / len(txns)

    with_hsn = sum(1 for t in txns if t.hsn_sac_code)
    hsn_rate = with_hsn / len(txns)

    score = (gstin_rate * 60 + hsn_rate * 40)
    return max(0, min(100, score * 100))


def _risk_level(reliability: float, anomaly_count: int) -> str:
    if reliability < 30 or anomaly_count > 10:
        return "critical"
    if reliability < 50 or anomaly_count > 5:
        return "high"
    if reliability < 70 or anomaly_count > 2:
        return "medium"
    return "low"


def _upsert_vendor_profile(db, org_id, vendor_name, gstin, tx_count, total_amount,
                           first_seen, last_seen, reliability, anomaly_count,
                           filing_consistency, risk_level):
    existing = db.query(models.VendorProfile).filter(
        models.VendorProfile.org_id == org_id,
        models.VendorProfile.vendor_name == vendor_name,
    ).first()

    if existing:
        existing.total_transactions = tx_count
        existing.total_amount = total_amount or 0
        existing.last_seen = last_seen or existing.last_seen
        existing.reliability_score = reliability
        existing.anomaly_count = anomaly_count
        existing.filing_consistency_score = filing_consistency
        existing.risk_level = risk_level
        existing.last_updated = datetime.now(timezone.utc)
    else:
        profile = models.VendorProfile(
            org_id=org_id,
            vendor_name=vendor_name,
            gstin=gstin,
            total_transactions=tx_count,
            total_amount=total_amount or 0,
            first_seen=first_seen,
            last_seen=last_seen,
            reliability_score=reliability,
            anomaly_count=anomaly_count,
            filing_consistency_score=filing_consistency,
            risk_level=risk_level,
            last_updated=datetime.now(timezone.utc),
        )
        db.add(profile)
    db.commit()
