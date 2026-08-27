import logging
import threading
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

import config
import database
import models
from services.ocr_service import extract_text_from_file
from services.llm_extractor import parse_invoice_text
from services.anomaly_service import check_anomalies
from services.audit_service import log_action

logger = logging.getLogger(__name__)

_job_queue: list[str] = []
_queue_lock = threading.Lock()
_queue_event = threading.Event()


def enqueue_job(job_id: str):
    if config.REDIS_URL:
        try:
            from tasks import process_document_task
            process_document_task.delay(job_id)
            return
        except Exception as e:
            logger.warning("Celery dispatch failed, falling back to in-process: %s", e)
    with _queue_lock:
        _job_queue.append(job_id)
    _queue_event.set()


def _get_next_job() -> Optional[str]:
    with _queue_lock:
        if not _job_queue:
            return None
        return _job_queue.pop(0)


def process_job(job_id: str):
    db: Session = database.SessionLocal()
    try:
        job = db.query(models.Job).filter(models.Job.id == job_id).first()
        if not job:
            logger.error("Job %s not found in database", job_id)
            return

        job.status = models.JobStatus.PROCESSING
        job.started_at = datetime.now(timezone.utc)
        db.commit()

        if job.job_type == models.JobType.DOCUMENT_PROCESS:
            _process_document(job, db)
        else:
            job.status = models.JobStatus.FAILED
            job.error_message = f"Unknown job type: {job.job_type}"
            db.commit()

    except Exception as e:
        logger.error("Job %s failed: %s", job_id, str(e), exc_info=True)
        try:
            job = db.query(models.Job).filter(models.Job.id == job_id).first()
            if job:
                job.status = models.JobStatus.FAILED
                job.error_message = str(e)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


def _process_document(job: models.Job, db: Session):
    from models import TransactionType, DocStatus

    doc = db.query(models.Document).filter(models.Document.id == job.document_id).first()
    if not doc:
        job.status = models.JobStatus.FAILED
        job.error_message = "Document not found"
        db.commit()
        return

    try:
        raw_text = extract_text_from_file(doc.file_path)
        parsed_data = parse_invoice_text(raw_text)

        if parsed_data:
            duplicate = db.query(models.Transaction).filter(
                models.Transaction.org_id == doc.org_id,
                models.Transaction.vendor_name == parsed_data.get("vendor_name"),
                models.Transaction.invoice_no == parsed_data.get("invoice_no"),
                models.Transaction.total_amount == float(parsed_data.get("total_amount", 0)),
            ).first()

            doc_gstin = parsed_data.get("gstin", "")
            transaction_type = TransactionType.SALE if doc_gstin == config.OUR_GSTIN else TransactionType.EXPENSE

            tx_date = None
            if parsed_data.get("date"):
                try:
                    tx_date = datetime.strptime(parsed_data["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    logger.warning("Failed to parse date: %s", parsed_data["date"])

            line_items = parsed_data.get("line_items")
            if isinstance(line_items, list):
                line_items = [li if isinstance(li, dict) else {} for li in line_items]

            tx = models.Transaction(
                org_id=doc.org_id,
                document_id=doc.id,
                transaction_type=transaction_type,
                classification=parsed_data.get("classification"),
                date=tx_date,
                vendor_name=parsed_data.get("vendor_name"),
                gstin=doc_gstin or parsed_data.get("gstin"),
                invoice_no=parsed_data.get("invoice_no"),
                total_amount=float(parsed_data.get("total_amount", 0.0)),
                gst_amount=float(parsed_data.get("gst_amount", 0.0)),
                cgst_amount=float(parsed_data.get("cgst_amount", 0.0)),
                sgst_amount=float(parsed_data.get("sgst_amount", 0.0)),
                igst_amount=float(parsed_data.get("igst_amount", 0.0)),
                line_items=line_items,
                place_of_supply=parsed_data.get("place_of_supply"),
                extraction_confidence=float(parsed_data.get("confidence", 0.5)),
                hsn_sac_code=parsed_data.get("hsn_sac_code"),
                reverse_charge=bool(parsed_data.get("reverse_charge", False)),
            )
            db.add(tx)
            db.commit()
            db.refresh(tx)

            anomalies = check_anomalies(tx, db, doc.org_id)
            if duplicate:
                anomalies.append({
                    "rule_id": "RULE_DUPLICATE_INVOICE",
                    "severity": "critical",
                    "description": "Likely duplicate of internal record",
                    "remediation_suggestion": "Verify with original invoice before processing.",
                })

            for a in anomalies:
                anom = models.Anomaly(
                    org_id=doc.org_id,
                    transaction_id=tx.id,
                    rule_id=a["rule_id"],
                    severity=a.get("severity", "medium"),
                    description=a["description"],
                    remediation_suggestion=a.get("remediation_suggestion"),
                )
                db.add(anom)

            doc.status = DocStatus.DONE
            doc.processed_at = datetime.now(timezone.utc)
            db.commit()

            log_action(
                db, doc.org_id, job.created_by,
                "document.processed", "document", doc.id,
                {"filename": doc.filename, "transaction_id": tx.id,
                 "confidence": parsed_data.get("confidence", 0)},
            )
        else:
            doc.status = DocStatus.FAILED
            doc.error_message = "No data could be extracted"
            db.commit()

        job.status = models.JobStatus.DONE
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

    except Exception as e:
        logger.error("Document processing error: %s", str(e), exc_info=True)
        doc.status = DocStatus.FAILED
        doc.error_message = str(e)
        job.status = models.JobStatus.FAILED
        job.error_message = str(e)
        job.completed_at = datetime.now(timezone.utc)
        db.commit()


def _worker_loop():
    logger.info("Background job worker started")
    while True:
        _queue_event.wait()
        _queue_event.clear()

        while True:
            job_id = _get_next_job()
            if not job_id:
                break
            process_job(job_id)


_worker_thread: Optional[threading.Thread] = None


def start_worker():
    global _worker_thread
    if _worker_thread and _worker_thread.is_alive():
        return
    _worker_thread = threading.Thread(target=_worker_loop, daemon=True, name="job-worker")
    _worker_thread.start()
    logger.info("Job worker thread started")
