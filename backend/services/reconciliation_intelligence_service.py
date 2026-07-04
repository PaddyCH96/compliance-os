import logging
import re
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import models

logger = logging.getLogger(__name__)


def detect_missing_invoices(
    db: Session, org_id: str, statement_id: str
) -> list[dict]:
    statement = db.query(models.BankStatement).filter(
        models.BankStatement.id == statement_id,
        models.BankStatement.org_id == org_id,
    ).first()
    if not statement:
        return []

    unmatched = db.query(models.BankTransaction).filter(
        models.BankTransaction.statement_id == statement_id,
        models.BankTransaction.matched_transaction_id.is_(None),
    ).all()

    missing = []
    for bt in unmatched:
        amount = bt.withdrawal or bt.deposit
        if amount <= 0:
            continue
        vendor_hint = _extract_vendor_hint(bt.description)
        missing.append({
            "bank_transaction_id": bt.id,
            "date": bt.date.isoformat() if bt.date else None,
            "amount": amount,
            "description": bt.description,
            "vendor_hint": vendor_hint,
            "type": "withdrawal" if bt.withdrawal > 0 else "deposit",
        })
    return missing


def detect_duplicate_payments(
    db: Session, org_id: str, statement_id: str
) -> list[dict]:
    duplicates = []
    bank_txns = db.query(models.BankTransaction).filter(
        models.BankTransaction.statement_id == statement_id,
    ).all()

    for i, a in enumerate(bank_txns):
        a_amount = a.withdrawal or a.deposit
        if a_amount <= 0:
            continue
        for b in bank_txns[i + 1:]:
            b_amount = b.withdrawal or b.deposit
            if abs(a_amount - b_amount) < 0.01:
                same_vendor = _vendor_match(a.description, b.description)
                if same_vendor and a.date and b.date:
                    diff = abs((a.date - b.date).days)
                    if diff <= 7:
                        duplicates.append({
                            "transaction_1_id": a.id,
                            "transaction_2_id": b.id,
                            "amount": a_amount,
                            "date_1": a.date.isoformat(),
                            "date_2": b.date.isoformat(),
                            "description_1": a.description,
                            "description_2": b.description,
                            "days_apart": diff,
                        })
    return duplicates


def generate_reconciliation_report(
    db: Session, org_id: str, statement_id: str
) -> dict:
    statement = db.query(models.BankStatement).filter(
        models.BankStatement.id == statement_id,
        models.BankStatement.org_id == org_id,
    ).first()
    if not statement:
        return {}

    total_bank = db.query(models.BankTransaction).filter(
        models.BankTransaction.statement_id == statement_id,
    ).count()

    matched = db.query(models.BankTransaction).filter(
        models.BankTransaction.statement_id == statement_id,
        models.BankTransaction.matched_transaction_id.isnot(None),
    ).count()

    unmatched = total_bank - matched

    missing_invoices = detect_missing_invoices(db, org_id, statement_id)
    duplicate_payments = detect_duplicate_payments(db, org_id, statement_id)

    result = db.query(models.ReconciliationResult).filter(
        models.ReconciliationResult.statement_id == statement_id,
    ).first()

    score = result.reconciliation_score if result else 0.0

    deductions = len(missing_invoices) * 5 + len(duplicate_payments) * 10
    adjusted_score = max(0, score - deductions)

    return {
        "statement_id": statement_id,
        "filename": statement.filename,
        "statement_month": statement.statement_month,
        "overall_score": round(adjusted_score, 1),
        "total_transactions": total_bank,
        "matched": matched,
        "unmatched": unmatched,
        "missing_invoices_count": len(missing_invoices),
        "duplicate_payments_count": len(duplicate_payments),
        "missing_invoices": missing_invoices[:10],
        "duplicate_payments": duplicate_payments[:10],
        "reasoning_chain": _build_recon_reasoning(score, adjusted_score, matched, total_bank, missing_invoices, duplicate_payments),
    }


def get_reconciliation_gaps(db: Session, org_id: str) -> dict:
    statements = db.query(models.BankStatement).filter(
        models.BankStatement.org_id == org_id,
    ).order_by(desc(models.BankStatement.uploaded_at)).all()

    total_unmatched = 0
    total_missing_invoices = 0
    total_duplicate_payments = 0
    months_with_gaps = []

    for stmt in statements:
        unmatched = db.query(models.BankTransaction).filter(
            models.BankTransaction.statement_id == stmt.id,
            models.BankTransaction.matched_transaction_id.is_(None),
        ).count()
        total_unmatched += unmatched
        missing = detect_missing_invoices(db, org_id, stmt.id)
        dups = detect_duplicate_payments(db, org_id, stmt.id)
        total_missing_invoices += len(missing)
        total_duplicate_payments += len(dups)
        if unmatched > 0 or missing:
            months_with_gaps.append({
                "statement_id": stmt.id,
                "month": stmt.statement_month,
                "unmatched": unmatched,
                "missing_invoices": len(missing),
                "duplicate_payments": len(dups),
            })

    return {
        "org_id": org_id,
        "total_statements": len(statements),
        "total_unmatched": total_unmatched,
        "total_missing_invoices": total_missing_invoices,
        "total_duplicate_payments": total_duplicate_payments,
        "months_with_gaps": months_with_gaps,
        "reasoning": f"Found {total_unmatched} unmatched transactions and {total_missing_invoices} potentially missing invoices across {len(months_with_gaps)} months",
    }


def _extract_vendor_hint(description: Optional[str]) -> Optional[str]:
    if not description:
        return None
    cleaned = re.sub(r'(UPI|NEFT|RTGS|IMPS|REF|TRF)[-\s]*\w*', '', description, flags=re.IGNORECASE)
    cleaned = re.sub(r'\d{6,}', '', cleaned).strip()
    return cleaned[:50] if cleaned else None


def _vendor_match(desc1: Optional[str], desc2: Optional[str]) -> bool:
    if not desc1 or not desc2:
        return False
    words1 = set(re.findall(r'[A-Za-z]{3,}', desc1.lower()))
    words2 = set(re.findall(r'[A-Za-z]{3,}', desc2.lower()))
    common = words1 & words2
    return len(common) >= 2


def _build_recon_reasoning(base_score, adjusted_score, matched, total, missing_invoices, duplicate_payments):
    chain = []
    chain.append({
        "step": 1,
        "rule": "MATCH_RATE",
        "description": f"{matched}/{total} bank transactions matched to invoices",
        "severity": "high" if matched / max(total, 1) < 0.7 else "medium" if matched / max(total, 1) < 0.9 else "low",
        "impact": round((matched / max(total, 1)) * 100, 1),
    })
    if missing_invoices:
        chain.append({
            "step": 2,
            "rule": "MISSING_INVOICES",
            "description": f"{len(missing_invoices)} bank payments have no matching invoice",
            "severity": "high" if len(missing_invoices) > 5 else "medium",
            "impact": -min(len(missing_invoices) * 5, 30),
        })
    if duplicate_payments:
        chain.append({
            "step": 3,
            "rule": "DUPLICATE_PAYMENTS",
            "description": f"{len(duplicate_payments)} potential duplicate payments detected",
            "severity": "critical" if len(duplicate_payments) > 2 else "high",
            "impact": -min(len(duplicate_payments) * 10, 40),
        })
    return chain
