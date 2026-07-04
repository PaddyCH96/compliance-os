"""Export data from SQLite MVP database to JSON for PostgreSQL import."""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["DATABASE_URL"] = "sqlite:///./compliance_os.db"

from database import SessionLocal
import models


def export():
    db = SessionLocal()
    output = {
        "exported_at": datetime.utcnow().isoformat(),
        "organizations": [],
        "users": [],
        "documents": [],
        "transactions": [],
        "anomalies": [],
    }

    orgs = db.query(models.Organization).all()
    for org in orgs:
        output["organizations"].append({
            "id": org.id,
            "name": org.name,
            "gstin": org.gstin,
            "email": org.email,
            "created_at": org.created_at.isoformat() if org.created_at else None,
        })

    users = db.query(models.User).all()
    for u in users:
        output["users"].append({
            "id": u.id,
            "org_id": u.org_id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.value if u.role else "viewer",
        })

    docs = db.query(models.Document).all()
    for d in docs:
        output["documents"].append({
            "id": d.id,
            "org_id": d.org_id,
            "filename": d.filename,
            "status": d.status.value if d.status else "UPLOADED",
            "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
        })

    txs = db.query(models.Transaction).all()
    for t in txs:
        output["transactions"].append({
            "id": t.id,
            "org_id": t.org_id,
            "document_id": t.document_id,
            "transaction_type": t.transaction_type.value if t.transaction_type else None,
            "classification": t.classification,
            "date": t.date.isoformat() if t.date else None,
            "vendor_name": t.vendor_name,
            "gstin": t.gstin,
            "invoice_no": t.invoice_no,
            "total_amount": t.total_amount,
            "gst_amount": t.gst_amount,
        })

    anoms = db.query(models.Anomaly).all()
    for a in anoms:
        output["anomalies"].append({
            "id": a.id,
            "org_id": a.org_id,
            "transaction_id": a.transaction_id,
            "rule_id": a.rule_id,
            "description": a.description,
            "severity": a.severity.value if hasattr(a, 'severity') and a.severity else "medium",
            "remediation_suggestion": getattr(a, 'remediation_suggestion', None),
        })

    db.close()

    with open("mvp_export.json", "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"Exported {len(output['organizations'])} orgs, {len(output['users'])} users, "
          f"{len(output['documents'])} docs, {len(output['transactions'])} txs, "
          f"{len(output['anomalies'])} anomalies to mvp_export.json")


if __name__ == "__main__":
    export()
