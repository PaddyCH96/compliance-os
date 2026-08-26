import logging
from sqlalchemy.orm import Session

import models
import database
import auth
import services.api_platform_service as api_platform_service

logger = logging.getLogger(__name__)


def reset_sandbox(db: Session):
    models.Base.metadata.drop_all(bind=database.engine)
    models.Base.metadata.create_all(bind=database.engine)
    logger.info("Sandbox database reset complete")
    return {"reset": True}


def seed_sandbox(db: Session):
    org = models.Organization(
        name="Sandbox Org",
        gstin="27SANDBOX0000A1Z5",
    )
    db.add(org)
    db.flush()

    user = models.User(
        email="admin@sandbox.com",
        org_id=org.id,
        role=models.UserRole.ADMIN,
        hashed_password=auth.hash_password("sandbox123!"),
    )
    db.add(user)
    db.flush()

    api_keys = [
        ("Read Only", ["transactions:read", "documents:read", "risk:read"], 120),
        ("Write", ["transactions:write", "documents:write"], 60),
        ("Full Access", ["*"], 200),
    ]
    for name, scopes, limit in api_keys:
        api_platform_service.generate_api_key(
            db, org_id=org.id, name=name, scopes=scopes, rate_limit=limit
        )

    from datetime import date, timedelta
    import random

    vendors = ["Tata Consultancy", "Infosys Ltd", "Wipro Technologies", "HCL Technologies", "Reliance Industries"]
    for i in range(5):
        txn = models.Transaction(
            org_id=org.id,
            date=date.today() - timedelta(days=random.randint(1, 30)),
            amount=round(random.uniform(1000, 50000), 2),
            vendor_name=vendors[i % len(vendors)],
            category="expense",
            gst_amount=round(random.uniform(100, 5000), 2),
            status="processed",
        )
        db.add(txn)

    db.commit()
    logger.info("Sandbox seeded: 1 org, 1 user, 3 api_keys, 5 transactions")
    return {"seeded": True, "users": 1, "api_keys": 3, "transactions": 5}
