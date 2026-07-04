import logging
import re
from typing import Optional
from sqlalchemy.orm import Session
import models
from services.audit_event_service import record_event

logger = logging.getLogger(__name__)


def create_rule(db: Session, org_id: str, name: str, rule_type: str,
                conditions: dict, actions: Optional[dict] = None,
                severity: str = "medium", priority: int = 100,
                created_by: Optional[str] = None) -> dict:
    rule = models.CustomRule(
        org_id=org_id,
        name=name,
        rule_type=rule_type,
        conditions=conditions,
        actions=actions or {},
        severity=severity,
        priority=priority,
        created_by=created_by,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)

    record_event(db, org_id, "rule.created", "custom_rule", rule.id,
                 "created", actor_id=created_by,
                 after_state={"name": name, "rule_type": rule_type})

    return _rule_to_dict(rule)


def update_rule(db: Session, rule_id: str, org_id: str,
                updates: dict, user_id: Optional[str] = None) -> dict:
    rule = db.query(models.CustomRule).filter(
        models.CustomRule.id == rule_id,
        models.CustomRule.org_id == org_id,
    ).first()
    if not rule:
        raise ValueError("Rule not found")

    before = _rule_to_dict(rule)
    for key in ("name", "description", "rule_type", "conditions", "actions",
                "severity", "priority", "enabled"):
        if key in updates:
            setattr(rule, key, updates[key])
    db.commit()

    record_event(db, org_id, "rule.updated", "custom_rule", rule_id,
                 "updated", actor_id=user_id,
                 before_state=before, after_state=_rule_to_dict(rule))

    return _rule_to_dict(rule)


def list_rules(db: Session, org_id: str) -> list[dict]:
    rules = db.query(models.CustomRule).filter(
        models.CustomRule.org_id == org_id,
    ).order_by(models.CustomRule.priority, models.CustomRule.created_at).all()
    return [_rule_to_dict(r) for r in rules]


def delete_rule(db: Session, rule_id: str, org_id: str) -> bool:
    rule = db.query(models.CustomRule).filter(
        models.CustomRule.id == rule_id,
        models.CustomRule.org_id == org_id,
    ).first()
    if not rule:
        return False
    db.delete(rule)
    db.commit()
    return True


def evaluate_custom_rules(db: Session, tx, org_id: str) -> list[dict]:
    rules = db.query(models.CustomRule).filter(
        models.CustomRule.org_id == org_id,
        models.CustomRule.enabled == True,
    ).order_by(models.CustomRule.priority).all()

    triggered = []
    for rule in rules:
        result = _evaluate_rule(rule, tx)
        if result:
            triggered.append({
                "rule_id": rule.id,
                "rule_name": rule.name,
                "rule_type": rule.rule_type,
                "severity": rule.severity,
                "description": result,
                "actions": rule.actions,
            })
    return triggered


def _evaluate_rule(rule: models.CustomRule, tx) -> Optional[str]:
    conditions = rule.conditions or {}
    field = conditions.get("field")
    operator = conditions.get("operator")
    value = conditions.get("value")

    if not field or not operator:
        return None

    tx_value = _get_tx_field(tx, field)
    if tx_value is None:
        return None

    if _apply_operator(tx_value, operator, value):
        template = conditions.get("description_template") or rule.name
        return _render_template(template, tx)
    return None


def _get_tx_field(tx, field: str):
    field_map = {
        "total_amount": tx.total_amount,
        "gst_amount": tx.gst_amount,
        "vendor_name": tx.vendor_name,
        "gstin": tx.gstin,
        "invoice_no": tx.invoice_no,
        "transaction_type": tx.transaction_type.value if tx.transaction_type else None,
        "hsn_sac_code": tx.hsn_sac_code,
        "place_of_supply": tx.place_of_supply,
        "extraction_confidence": tx.extraction_confidence,
    }
    return field_map.get(field)


def _apply_operator(tx_value, operator, condition_value) -> bool:
    try:
        if operator == "equals":
            return str(tx_value) == str(condition_value)
        elif operator == "not_equals":
            return str(tx_value) != str(condition_value)
        elif operator == "greater_than":
            return float(tx_value) > float(condition_value)
        elif operator == "less_than":
            return float(tx_value) < float(condition_value)
        elif operator == "contains":
            return str(condition_value).lower() in str(tx_value).lower()
        elif operator == "in":
            return str(tx_value) in [str(v) for v in (condition_value or [])]
        elif operator == "not_in":
            return str(tx_value) not in [str(v) for v in (condition_value or [])]
        elif operator == "between":
            if isinstance(condition_value, list) and len(condition_value) == 2:
                return float(condition_value[0]) <= float(tx_value) <= float(condition_value[1])
        elif operator == "regex":
            return bool(re.search(str(condition_value), str(tx_value)))
    except (ValueError, TypeError):
        return False
    return False


def _render_template(template: str, tx) -> str:
    context = {
        "vendor_name": tx.vendor_name or "Unknown",
        "total_amount": tx.total_amount or 0,
        "gst_amount": tx.gst_amount or 0,
        "invoice_no": tx.invoice_no or "N/A",
        "gstin": tx.gstin or "Missing",
        "transaction_type": tx.transaction_type.value if tx.transaction_type else "Unknown",
    }
    for key, val in context.items():
        template = template.replace(f"{{{{{key}}}}}", str(val))
    return template


def _rule_to_dict(r: models.CustomRule) -> dict:
    return {
        "id": r.id,
        "name": r.name,
        "description": r.description,
        "rule_type": r.rule_type,
        "enabled": r.enabled,
        "severity": r.severity,
        "conditions": r.conditions,
        "actions": r.actions,
        "priority": r.priority,
        "created_by": r.created_by,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
