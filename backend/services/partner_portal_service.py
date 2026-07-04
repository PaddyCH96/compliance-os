import logging
from typing import Optional
from sqlalchemy.orm import Session
import models
from services.executive_reporting_service import get_compliance_posture

logger = logging.getLogger(__name__)


def register_partner(db: Session, name: str, contact_email: str,
                     contact_phone: Optional[str] = None) -> dict:
    org = models.PartnerOrg(
        name=name,
        contact_email=contact_email,
        contact_phone=contact_phone,
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return {"id": org.id, "name": org.name, "contact_email": org.contact_email}


def link_partner_user(db: Session, partner_org_id: str, user_id: str,
                      role: str = "viewer") -> dict:
    existing = db.query(models.PartnerUser).filter(
        models.PartnerUser.partner_org_id == partner_org_id,
        models.PartnerUser.user_id == user_id,
    ).first()
    if existing:
        existing.role = role
    else:
        existing = models.PartnerUser(
            partner_org_id=partner_org_id,
            user_id=user_id,
            role=role,
        )
        db.add(existing)
    db.commit()
    db.refresh(existing)
    return {"id": existing.id, "partner_org_id": partner_org_id,
            "user_id": user_id, "role": role}


def add_client_relationship(db: Session, partner_org_id: str,
                            client_org_id: str,
                            access_level: str = "readonly") -> dict:
    rel = models.ClientRelationship(
        partner_org_id=partner_org_id,
        client_org_id=client_org_id,
        access_level=access_level,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return {"id": rel.id, "client_org_id": client_org_id, "access_level": access_level}


def list_client_orgs(db: Session, partner_org_id: str) -> list[dict]:
    rels = db.query(models.ClientRelationship).filter(
        models.ClientRelationship.partner_org_id == partner_org_id,
        models.ClientRelationship.active == True,
    ).all()

    clients = []
    for rel in rels:
        org = db.query(models.Organization).filter(
            models.Organization.id == rel.client_org_id,
        ).first()
        if org:
            posture = get_compliance_posture(db, org.id)
            clients.append({
                "org_id": org.id,
                "name": org.name,
                "gstin": org.gstin,
                "access_level": rel.access_level,
                "compliance_score": posture.get("current_risk_score"),
                "filing_readiness": posture.get("current_filing_readiness"),
                "open_anomalies": posture.get("open_anomalies"),
                "open_workflows": posture.get("open_workflows"),
            })
    return clients


def get_partner_dashboard(db: Session, partner_org_id: str) -> dict:
    clients = list_client_orgs(db, partner_org_id)
    total = len(clients)
    healthy = sum(1 for c in clients if (c.get("compliance_score") or 100) >= 80)
    moderate = sum(1 for c in clients if 60 <= (c.get("compliance_score") or 0) < 80)
    critical = sum(1 for c in clients if (c.get("compliance_score") or 0) < 60)

    return {
        "total_clients": total,
        "active_clients": total,
        "compliance_summary": {
            "healthy": healthy,
            "moderate": moderate,
            "critical": critical,
        },
        "clients": clients,
    }


def get_partner_user_orgs(db: Session, user_id: str) -> list[dict]:
    partner_user = db.query(models.PartnerUser).filter(
        models.PartnerUser.user_id == user_id,
    ).first()
    if not partner_user:
        return []
    return list_client_orgs(db, partner_user.partner_org_id)
