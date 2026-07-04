import csv
import io
import logging
from datetime import datetime, timezone
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
import models

logger = logging.getLogger(__name__)


def parse_bank_csv(content: str) -> List[dict]:
    reader = csv.DictReader(io.StringIO(content))
    rows = []
    for row in reader:
        entry = {
            "date": _parse_date(row.get("Date", "")),
            "description": row.get("Description", "").strip(),
            "reference": row.get("Reference", row.get("Ref", "")).strip(),
            "withdrawal": _parse_amount(row.get("Withdrawal", "0")),
            "deposit": _parse_amount(row.get("Deposit", "0")),
            "balance": _parse_amount(row.get("Balance", "0")),
        }
        rows.append(entry)
    return rows


def _parse_date(val: str) -> Optional[datetime]:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(val.strip(), fmt).replace(tzinfo=timezone.utc)
        except (ValueError, AttributeError):
            continue
    return None


def _parse_amount(val: str) -> float:
    try:
        return float(val.strip().replace(",", ""))
    except (ValueError, AttributeError):
        return 0.0


def match_transactions(
    db: Session,
    org_id: str,
    bank_txns: List[dict],
) -> Tuple[List[models.BankTransaction], List[dict]]:
    matched = []
    unmatched = []

    invoice_txns = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
    ).all()

    for entry in bank_txns:
        amount = entry["deposit"] or entry["withdrawal"]
        match = _find_match(entry, amount, invoice_txns)
        bt = models.BankTransaction(
            date=entry["date"],
            description=entry["description"],
            reference=entry["reference"],
            withdrawal=entry["withdrawal"],
            deposit=entry["deposit"],
            balance=entry["balance"],
            matched_transaction_id=match.id if match else None,
        )
        if match:
            matched.append(bt)
        else:
            unmatched.append(bt)

    return matched, unmatched


def _find_match(entry: dict, amount: float, invoice_txns: list) -> Optional[models.Transaction]:
    for tx in invoice_txns:
        if abs(tx.total_amount - amount) < 0.01:
            if tx.date and entry["date"]:
                diff_days = abs((tx.date - entry["date"]).days)
                if diff_days <= 3:
                    return tx
    for tx in invoice_txns:
        if abs(tx.total_amount - amount) / max(tx.total_amount, 0.01) < 0.05:
            if tx.date and entry["date"]:
                diff_days = abs((tx.date - entry["date"]).days)
                if diff_days <= 7:
                    return tx
    return None


def compute_reconciliation_score(matched_count: int, total_count: int) -> float:
    if total_count == 0:
        return 100.0
    return round((matched_count / total_count) * 100, 1)
