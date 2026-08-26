import hashlib
import logging
import os
from datetime import datetime, timezone

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Request
from sqlalchemy.orm import Session

import config
from database import get_db
import models
import schemas
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from middleware.metrics import get_request_id
from services.audit_service import log_action
from services.ocr_service import extract_text_from_file
from services.llm_extractor import parse_invoice_text
from services.anomaly_service import check_anomalies

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["upload"])

os.makedirs(config.UPLOAD_DIR, exist_ok=True)


@router.post("/", response_model=schemas.DocumentResponse)
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("documents:write")),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    safe_filename = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{os.path.basename(file.filename)}"
    file_location = os.path.join(config.UPLOAD_DIR, safe_filename)

    content = await file.read()
    if len(content) > config.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds maximum size of 10MB")

    expected_mime = config.ALLOWED_EXTENSIONS_MAP.get(ext)
    if expected_mime:
        import magic_bytes
        if not magic_bytes.check_mime(content, expected_mime):
            raise HTTPException(status_code=400, detail=f"File content does not match expected type for {ext}")

    content_hash = hashlib.sha256(content).hexdigest()
    existing = db.query(models.Document).filter(
        models.Document.org_id == principal.org_id,
        models.Document.content_hash == content_hash,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Duplicate upload — this file has already been uploaded")

    with open(file_location, "wb") as buffer:
        buffer.write(content)

    doc = models.Document(
        org_id=principal.org_id,
        filename=file.filename,
        file_path=file_location,
        file_type=ext,
        file_size=len(content),
        content_hash=content_hash,
        status=models.DocStatus.PROCESSING,
        uploaded_by=principal.user_id if isinstance(principal, UserPrincipal) else None,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        raw_text = extract_text_from_file(file_location)
        parsed_data = parse_invoice_text(raw_text)

        if parsed_data:
            duplicate = db.query(models.Transaction).filter(
                models.Transaction.org_id == principal.org_id,
                models.Transaction.vendor_name == parsed_data.get("vendor_name"),
                models.Transaction.invoice_no == parsed_data.get("invoice_no"),
                models.Transaction.total_amount == float(parsed_data.get("total_amount", 0)),
            ).first()

            from models import TransactionType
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
                org_id=principal.org_id,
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

            anomalies = check_anomalies(tx, db, principal.org_id)
            if duplicate:
                anomalies.append({
                    "rule_id": "RULE_DUPLICATE_INVOICE",
                    "severity": "critical",
                    "description": "Likely duplicate of internal record",
                    "remediation_suggestion": "Verify with original invoice before processing.",
                })

            for a in anomalies:
                anom = models.Anomaly(
                    org_id=principal.org_id,
                    transaction_id=tx.id,
                    rule_id=a["rule_id"],
                    severity=a.get("severity", "medium"),
                    description=a["description"],
                    remediation_suggestion=a.get("remediation_suggestion"),
                )
                db.add(anom)

            doc.status = models.DocStatus.DONE
            doc.processed_at = datetime.now(timezone.utc)
            db.commit()

            user_id = principal.user_id if isinstance(principal, UserPrincipal) else None
            log_action(
                db, principal.org_id, user_id,
                "document.processed", "document", doc.id,
                {"filename": file.filename, "transaction_id": tx.id,
                 "confidence": parsed_data.get("confidence", 0)},
                ip_address=request.client.host if request.client else None,
                request_id=get_request_id(request),
            )
        else:
            doc.status = models.DocStatus.FAILED
            doc.error_message = "No data could be extracted"
            db.commit()

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error processing document %s: %s", file.filename, str(e), exc_info=True)
        doc.status = models.DocStatus.FAILED
        doc.error_message = str(e)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")

    db.refresh(doc)
    return doc


@router.post("/async", response_model=schemas.JobResponse)
async def upload_file_async(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("documents:write")),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    safe_filename = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{os.path.basename(file.filename)}"
    file_location = os.path.join(config.UPLOAD_DIR, safe_filename)

    content = await file.read()
    if len(content) > config.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds maximum size of 10MB")

    expected_mime = config.ALLOWED_EXTENSIONS_MAP.get(ext)
    if expected_mime:
        import magic_bytes
        if not magic_bytes.check_mime(content, expected_mime):
            raise HTTPException(status_code=400, detail=f"File content does not match expected type for {ext}")

    content_hash = hashlib.sha256(content).hexdigest()
    existing = db.query(models.Document).filter(
        models.Document.org_id == principal.org_id,
        models.Document.content_hash == content_hash,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Duplicate upload — this file has already been uploaded")

    with open(file_location, "wb") as buffer:
        buffer.write(content)

    user_id = principal.user_id if isinstance(principal, UserPrincipal) else None

    doc = models.Document(
        org_id=principal.org_id,
        filename=file.filename,
        file_path=file_location,
        file_type=ext,
        file_size=len(content),
        content_hash=content_hash,
        status=models.DocStatus.UPLOADED,
        uploaded_by=user_id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    job = models.Job(
        org_id=principal.org_id,
        job_type=models.JobType.DOCUMENT_PROCESS,
        status=models.JobStatus.QUEUED,
        document_id=doc.id,
        created_by=user_id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    from job_processor import enqueue_job, start_worker
    start_worker()
    enqueue_job(job.id)

    log_action(
        db, principal.org_id, user_id,
        "document.queued", "document", doc.id,
        {"filename": file.filename, "job_id": job.id},
        ip_address=request.client.host if request.client else None,
        request_id=get_request_id(request),
    )

    return schemas.JobResponse(
        job_id=job.id,
        document_id=doc.id,
        status=job.status.value,
    )


@router.get("/jobs/{job_id}", response_model=schemas.JobResponse)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("documents:read")),
):
    job = db.query(models.Job).filter(
        models.Job.id == job_id,
        models.Job.org_id == principal.org_id,
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return schemas.JobResponse(
        job_id=job.id,
        document_id=job.document_id,
        status=job.status.value,
        error_message=job.error_message,
    )
