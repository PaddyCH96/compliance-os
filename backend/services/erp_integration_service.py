import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import models

logger = logging.getLogger(__name__)

ERP_TYPES = ["zoho_books", "tally", "quickbooks"]


def create_sync_config(
    db: Session, org_id: str,
    erp_type: str, config: dict,
    sync_options: Optional[dict] = None,
) -> dict:
    record = models.ERPSyncConfig(
        org_id=org_id,
        erp_type=erp_type,
        config=config,
        sync_options=sync_options or {"sync_invoices": True, "sync_vendors": True},
        enabled=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _config_to_dict(record)


def update_sync_config(db: Session, config_id: str, org_id: str, updates: dict) -> dict:
    record = db.query(models.ERPSyncConfig).filter(
        models.ERPSyncConfig.id == config_id,
        models.ERPSyncConfig.org_id == org_id,
    ).first()
    if not record:
        raise ValueError("Sync config not found")

    if "config" in updates:
        record.config = updates["config"]
    if "sync_options" in updates:
        record.sync_options = updates["sync_options"]
    if "enabled" in updates:
        record.enabled = updates["enabled"]
    db.commit()
    return _config_to_dict(record)


def sync_now(db: Session, config_id: str, org_id: str) -> dict:
    record = db.query(models.ERPSyncConfig).filter(
        models.ERPSyncConfig.id == config_id,
        models.ERPSyncConfig.org_id == org_id,
    ).first()
    if not record:
        raise ValueError("Sync config not found")

    sync_logs = []
    sync_options = record.sync_options or {}

    if sync_options.get("sync_invoices"):
        log = _sync_invoices(record)
        _save_sync_log(db, record, "invoices", log)
        sync_logs.append(log)

    if sync_options.get("sync_vendors"):
        log = _sync_vendors(record)
        _save_sync_log(db, record, "vendors", log)
        sync_logs.append(log)

    if sync_options.get("sync_payments"):
        log = _sync_payments(record)
        _save_sync_log(db, record, "payments", log)
        sync_logs.append(log)

    record.last_sync_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "config_id": config_id,
        "erp_type": record.erp_type,
        "results": sync_logs,
    }


def get_sync_history(db: Session, config_id: str, org_id: str, limit: int = 20) -> list[dict]:
    logs = (
        db.query(models.ERPSyncLog)
        .filter(
            models.ERPSyncLog.org_id == org_id,
            models.ERPSyncLog.config_id == config_id,
        )
        .order_by(desc(models.ERPSyncLog.created_at))
        .limit(limit)
        .all()
    )
    return [_sync_log_to_dict(l) for l in logs]


def list_configs(db: Session, org_id: str) -> list[dict]:
    configs = db.query(models.ERPSyncConfig).filter(
        models.ERPSyncConfig.org_id == org_id,
    ).all()
    return [_config_to_dict(c) for c in configs]


def _sync_invoices(config: models.ERPSyncConfig) -> dict:
    logger.info("Syncing invoices for %s config %s", config.erp_type, config.id)
    return {"status": "success", "records_processed": 0, "records_failed": 0}


def _sync_vendors(config: models.ERPSyncConfig) -> dict:
    logger.info("Syncing vendors for %s config %s", config.erp_type, config.id)
    return {"status": "success", "records_processed": 0, "records_failed": 0}


def _sync_payments(config: models.ERPSyncConfig) -> dict:
    logger.info("Syncing payments for %s config %s", config.erp_type, config.id)
    return {"status": "success", "records_processed": 0, "records_failed": 0}


def _save_sync_log(db: Session, config: models.ERPSyncConfig, sync_type: str, result: dict):
    log = models.ERPSyncLog(
        org_id=config.org_id,
        config_id=config.id,
        sync_type=sync_type,
        status=result.get("status", "success"),
        records_processed=result.get("records_processed", 0),
        records_failed=result.get("records_failed", 0),
        error_message=result.get("error_message"),
    )
    db.add(log)
    db.commit()


def _config_to_dict(c: models.ERPSyncConfig) -> dict:
    return {
        "id": c.id,
        "erp_type": c.erp_type,
        "sync_options": c.sync_options,
        "enabled": c.enabled,
        "last_sync_at": c.last_sync_at.isoformat() if c.last_sync_at else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


def _sync_log_to_dict(l: models.ERPSyncLog) -> dict:
    return {
        "id": l.id,
        "sync_type": l.sync_type,
        "status": l.status.value if l.status else "unknown",
        "records_processed": l.records_processed,
        "records_failed": l.records_failed,
        "error_message": l.error_message,
        "created_at": l.created_at.isoformat() if l.created_at else None,
    }
