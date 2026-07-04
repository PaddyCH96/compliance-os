import hashlib
import hmac
import json
import logging
import secrets
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import httpx

import models

logger = logging.getLogger(__name__)

API_KEY_PREFIX = "cos_"


def generate_api_key(db: Session, org_id: str, name: str,
                     scopes: Optional[list] = None,
                     rate_limit: int = 60) -> dict:
    raw_key = API_KEY_PREFIX + secrets.token_hex(30)
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    key_prefix = raw_key[:12]

    record = models.ApiKey(
        org_id=org_id,
        key_prefix=key_prefix,
        key_hash=key_hash,
        name=name,
        scopes=scopes or ["*"],
        rate_limit=rate_limit,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "key": raw_key,
        "key_prefix": key_prefix,
        "name": name,
        "scopes": scopes or ["*"],
        "rate_limit": rate_limit,
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }


def validate_api_key(db: Session, raw_key: str) -> Optional[models.ApiKey]:
    if not raw_key.startswith(API_KEY_PREFIX):
        return None
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    record = db.query(models.ApiKey).filter(
        models.ApiKey.key_hash == key_hash,
        models.ApiKey.enabled == True,
    ).first()
    if not record:
        return None
    if record.expires_at and record.expires_at < datetime.now(timezone.utc):
        return None
    record.last_used_at = datetime.now(timezone.utc)
    db.commit()
    return record


def revoke_api_key(db: Session, key_id: str, org_id: str) -> bool:
    record = db.query(models.ApiKey).filter(
        models.ApiKey.id == key_id,
        models.ApiKey.org_id == org_id,
    ).first()
    if not record:
        return False
    record.enabled = False
    db.commit()
    return True


def list_api_keys(db: Session, org_id: str) -> list[dict]:
    keys = db.query(models.ApiKey).filter(
        models.ApiKey.org_id == org_id,
    ).order_by(desc(models.ApiKey.created_at)).all()
    return [
        {
            "id": k.id, "key_prefix": k.key_prefix, "name": k.name,
            "scopes": k.scopes, "rate_limit": k.rate_limit,
            "enabled": k.enabled, "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            "created_at": k.created_at.isoformat() if k.created_at else None,
        }
        for k in keys
    ]


def create_webhook(db: Session, org_id: str, url: str, events: list,
                   secret: Optional[str] = None) -> dict:
    webhook_secret = secret or secrets.token_hex(16)
    sub = models.WebhookSubscription(
        org_id=org_id, url=url, events=events, secret=webhook_secret,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return _webhook_to_dict(sub)


def update_webhook(db: Session, webhook_id: str, org_id: str,
                   updates: dict) -> Optional[dict]:
    sub = db.query(models.WebhookSubscription).filter(
        models.WebhookSubscription.id == webhook_id,
        models.WebhookSubscription.org_id == org_id,
    ).first()
    if not sub:
        return None
    for key in ("url", "events", "enabled"):
        if key in updates:
            setattr(sub, key, updates[key])
    db.commit()
    return _webhook_to_dict(sub)


def delete_webhook(db: Session, webhook_id: str, org_id: str) -> bool:
    sub = db.query(models.WebhookSubscription).filter(
        models.WebhookSubscription.id == webhook_id,
        models.WebhookSubscription.org_id == org_id,
    ).first()
    if not sub:
        return False
    sub.enabled = False
    db.commit()
    return True


def list_webhooks(db: Session, org_id: str) -> list[dict]:
    subs = db.query(models.WebhookSubscription).filter(
        models.WebhookSubscription.org_id == org_id,
    ).order_by(desc(models.WebhookSubscription.created_at)).all()
    return [_webhook_to_dict(s) for s in subs]


def deliver_webhook(db: Session, sub: models.WebhookSubscription,
                    event_type: str, payload: dict) -> dict:
    body = json.dumps({
        "event": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }, default=str)

    signature = hmac.new(
        (sub.secret or "").encode(), body.encode(), hashlib.sha256
    ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-ComplianceOS-Signature": f"sha256={signature}",
        "X-ComplianceOS-Event": event_type,
    }

    log = models.WebhookEvent(
        org_id=sub.org_id,
        subscription_id=sub.id,
        event_type=event_type,
        payload=payload,
        status="delivering",
    )
    db.add(log)
    db.commit()

    try:
        resp = httpx.post(sub.url, content=body, headers=headers, timeout=15)
        log.status = "delivered" if resp.is_success else "failed"
        log.response_code = resp.status_code
        log.response_body = resp.text[:500]
        sub.last_delivery_at = datetime.now(timezone.utc)
        db.commit()
        return {"status": log.status, "response_code": resp.status_code}
    except Exception as e:
        log.status = "failed"
        log.response_body = str(e)[:500]
        log.retry_count = 1
        db.commit()
        return {"status": "failed", "error": str(e)}


def get_webhook_history(db: Session, sub_id: str, org_id: str, limit: int = 20) -> list[dict]:
    events = db.query(models.WebhookEvent).filter(
        models.WebhookEvent.subscription_id == sub_id,
        models.WebhookEvent.org_id == org_id,
    ).order_by(desc(models.WebhookEvent.created_at)).limit(limit).all()
    return [
        {
            "id": e.id, "event_type": e.event_type, "status": e.status,
            "response_code": e.response_code, "retry_count": e.retry_count,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]


def record_usage(db: Session, org_id: str, endpoint: str, method: str,
                 status_code: int, api_key_id: Optional[str] = None,
                 ip_address: Optional[str] = None):
    record = models.UsageRecord(
        org_id=org_id,
        api_key_id=api_key_id,
        endpoint=endpoint,
        method=method,
        status_code=status_code,
        ip_address=ip_address,
    )
    db.add(record)
    db.commit()


def get_usage_stats(db: Session, org_id: str, period: str = "30d") -> dict:
    records = db.query(models.UsageRecord).filter(
        models.UsageRecord.org_id == org_id,
    ).all()

    total = len(records)
    by_endpoint = {}
    for r in records:
        ep = r.endpoint.split("?")[0] if r.endpoint else "unknown"
        by_endpoint[ep] = by_endpoint.get(ep, 0) + 1

    top_endpoints = sorted(by_endpoint.items(), key=lambda x: -x[1])[:10]

    return {
        "total_requests": total,
        "top_endpoints": [{"endpoint": ep, "count": c} for ep, c in top_endpoints],
    }


def _webhook_to_dict(s: models.WebhookSubscription) -> dict:
    return {
        "id": s.id, "url": s.url, "events": s.events,
        "enabled": s.enabled,
        "last_delivery_at": s.last_delivery_at.isoformat() if s.last_delivery_at else None,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }
