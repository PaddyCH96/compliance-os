import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Float, DateTime, ForeignKey, Enum, JSON, Boolean, Text, Integer, BigInteger
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from database import Base


def gen_uuid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


class DocStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    DONE = "DONE"
    FAILED = "FAILED"


class JobStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    DONE = "DONE"
    FAILED = "FAILED"


class JobType(str, enum.Enum):
    DOCUMENT_PROCESS = "DOCUMENT_PROCESS"


class TaskStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskPriority(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class WorkflowState(str, enum.Enum):
    NEW = "NEW"
    IN_PROGRESS = "IN_PROGRESS"
    AWAITING_INFO = "AWAITING_INFO"
    RESOLVED = "RESOLVED"
    ESCALATED = "ESCALATED"
    CLOSED = "CLOSED"


class WorkflowType(str, enum.Enum):
    MISSING_INVOICE = "missing_invoice"
    GST_MISMATCH = "gst_mismatch"
    VENDOR_VERIFICATION = "vendor_verification"
    FILING_READINESS = "filing_readiness"


class FilingPackageStatus(str, enum.Enum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    FILED = "filed"


class ApprovalStatus(str, enum.Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"


class SyncStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"


class TransactionType(str, enum.Enum):
    SALE = "SALE"
    EXPENSE = "EXPENSE"


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    ACCOUNTANT = "accountant"
    VIEWER = "viewer"


class AnomalySeverity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    gstin = Column(String, nullable=True)
    address = Column(Text, nullable=True)
    email = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    users = relationship("User", back_populates="organization")
    documents = relationship("Document", back_populates="organization")


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    role = Column(Enum(UserRole), default=UserRole.VIEWER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)

    organization = relationship("Organization", back_populates="users")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=True)
    file_type = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    content_hash = Column(String, nullable=True, index=True)
    status = Column(Enum(DocStatus), default=DocStatus.UPLOADED, index=True)
    uploaded_by = Column(String, ForeignKey("users.id"), nullable=True)
    error_message = Column(Text, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)
    processed_at = Column(DateTime(timezone=True), nullable=True)

    organization = relationship("Organization", back_populates="documents")
    transactions = relationship("Transaction", back_populates="document")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    transaction_type = Column(Enum(TransactionType), index=True)
    classification = Column(String, nullable=True)
    date = Column(DateTime(timezone=True), nullable=True, index=True)
    vendor_name = Column(String, nullable=True, index=True)
    gstin = Column(String, nullable=True)
    invoice_no = Column(String, nullable=True)
    total_amount = Column(Float, default=0.0)
    gst_amount = Column(Float, default=0.0)
    cgst_amount = Column(Float, default=0.0)
    sgst_amount = Column(Float, default=0.0)
    igst_amount = Column(Float, default=0.0)
    place_of_supply = Column(String, nullable=True)
    line_items = Column(JSON, nullable=True)
    extraction_confidence = Column(Float, default=0.0)
    hsn_sac_code = Column(String, nullable=True)
    reverse_charge = Column(Boolean, default=False)

    document = relationship("Document", back_populates="transactions")
    anomalies = relationship("Anomaly", back_populates="transaction")
    bank_matches = relationship("BankTransaction", back_populates="matched_transaction")


class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    transaction_id = Column(String, ForeignKey("transactions.id"), nullable=False)
    rule_id = Column(String, nullable=False)
    severity = Column(Enum(AnomalySeverity), default=AnomalySeverity.MEDIUM, index=True)
    description = Column(Text, nullable=False)
    remediation_suggestion = Column(Text, nullable=True)
    resolved = Column(Boolean, default=False, index=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    transaction = relationship("Transaction", back_populates="anomalies")


class BankStatement(Base):
    __tablename__ = "bank_statements"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False)
    filename = Column(String, nullable=False)
    statement_month = Column(String, nullable=True)
    uploaded_by = Column(String, ForeignKey("users.id"), nullable=True)
    total_deposits = Column(Float, default=0.0)
    total_withdrawals = Column(Float, default=0.0)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)

    transactions = relationship("BankTransaction", back_populates="statement")


class BankTransaction(Base):
    __tablename__ = "bank_transactions"

    id = Column(String, primary_key=True, default=gen_uuid)
    statement_id = Column(String, ForeignKey("bank_statements.id"), nullable=False)
    date = Column(DateTime(timezone=True), nullable=True)
    description = Column(String, nullable=True)
    reference = Column(String, nullable=True)
    withdrawal = Column(Float, default=0.0)
    deposit = Column(Float, default=0.0)
    balance = Column(Float, default=0.0)
    matched_transaction_id = Column(String, ForeignKey("transactions.id"), nullable=True)

    statement = relationship("BankStatement", back_populates="transactions")
    matched_transaction = relationship("Transaction", back_populates="bank_matches")


class ReconciliationResult(Base):
    __tablename__ = "reconciliation_results"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False)
    statement_id = Column(String, ForeignKey("bank_statements.id"), nullable=False)
    total_matched = Column(Integer, default=0)
    total_unmatched = Column(Integer, default=0)
    reconciliation_score = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    statement = relationship("BankStatement")


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    job_type = Column(Enum(JobType), nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED, index=True)
    document_id = Column(String, ForeignKey("documents.id"), nullable=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    result = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class VendorProfile(Base):
    __tablename__ = "vendor_profiles"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    vendor_name = Column(String, nullable=False)
    gstin = Column(String, nullable=True, index=True)
    total_transactions = Column(Integer, default=0)
    total_amount = Column(Float, default=0.0)
    first_seen = Column(DateTime(timezone=True), nullable=True)
    last_seen = Column(DateTime(timezone=True), nullable=True)
    reliability_score = Column(Float, default=50.0)
    anomaly_count = Column(Integer, default=0)
    filing_consistency_score = Column(Float, default=50.0)
    risk_level = Column(String, default="medium")
    last_updated = Column(DateTime(timezone=True), default=utcnow)


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    month = Column(String, nullable=False, index=True)
    overall_score = Column(Float, default=100.0)
    missing_gstin_score = Column(Float, default=0.0)
    duplicate_invoice_score = Column(Float, default=0.0)
    abnormal_spending_score = Column(Float, default=0.0)
    revenue_anomaly_score = Column(Float, default=0.0)
    vendor_concentration_score = Column(Float, default=0.0)
    tax_mismatch_score = Column(Float, default=0.0)
    filing_risk_score = Column(Float, default=0.0)
    reasoning_chain = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class FilingReadiness(Base):
    __tablename__ = "filing_readiness"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    month = Column(String, nullable=False, index=True)
    overall_score = Column(Float, default=0.0)
    missing_document_count = Column(Integer, default=0)
    outstanding_anomaly_count = Column(Integer, default=0)
    reconciliation_gap_count = Column(Integer, default=0)
    blockers = Column(JSON, nullable=True)
    checklist = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    forecast_type = Column(String, nullable=False, index=True)
    month = Column(String, nullable=False)
    predicted_value = Column(Float, default=0.0)
    confidence_interval_lower = Column(Float, default=0.0)
    confidence_interval_upper = Column(Float, default=0.0)
    actual_value = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CopilotQuery(Base):
    __tablename__ = "copilot_queries"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    query_text = Column(Text, nullable=False)
    intent = Column(String, nullable=True)
    response_text = Column(Text, nullable=True)
    sources = Column(JSON, nullable=True)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WorkflowDefinition(Base):
    __tablename__ = "workflow_definitions"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    workflow_type = Column(Enum(WorkflowType), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    states = Column(JSON, nullable=True)
    transitions = Column(JSON, nullable=True)
    sla_hours = Column(Integer, default=48)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WorkflowInstance(Base):
    __tablename__ = "workflow_instances"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    workflow_type = Column(Enum(WorkflowType), nullable=False, index=True)
    current_state = Column(Enum(WorkflowState), default=WorkflowState.NEW, index=True)
    entity_type = Column(String, nullable=True)
    entity_id = Column(String, nullable=True, index=True)
    assigned_to = Column(String, ForeignKey("users.id"), nullable=True)
    priority = Column(Enum(TaskPriority), default=TaskPriority.MEDIUM)
    sla_deadline = Column(DateTime(timezone=True), nullable=True)
    escalated = Column(Boolean, default=False)
    context_data = Column(JSON, nullable=True)
    is_open = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    tasks = relationship("Task", back_populates="workflow")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    workflow_id = Column(String, ForeignKey("workflow_instances.id"), nullable=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    assigned_to = Column(String, ForeignKey("users.id"), nullable=True)
    priority = Column(Enum(TaskPriority), default=TaskPriority.MEDIUM)
    status = Column(Enum(TaskStatus), default=TaskStatus.OPEN, index=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    workflow = relationship("WorkflowInstance", back_populates="tasks")


class NotificationConfig(Base):
    __tablename__ = "notification_configs"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    email_enabled = Column(Boolean, default=False)
    smtp_host = Column(String, nullable=True)
    smtp_port = Column(Integer, default=587)
    smtp_user = Column(String, nullable=True)
    smtp_password = Column(String, nullable=True)
    smtp_from = Column(String, nullable=True)
    slack_webhook = Column(String, nullable=True)
    reminder_days_before = Column(Integer, default=7)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    channel = Column(String, nullable=False)
    recipient = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String, default="sent")
    related_type = Column(String, nullable=True)
    related_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ERPSyncConfig(Base):
    __tablename__ = "erp_sync_configs"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    erp_type = Column(String, nullable=False)
    config = Column(JSON, nullable=True)
    sync_options = Column(JSON, nullable=True)
    enabled = Column(Boolean, default=False)
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ERPSyncLog(Base):
    __tablename__ = "erp_sync_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    config_id = Column(String, ForeignKey("erp_sync_configs.id"), nullable=True)
    sync_type = Column(String, nullable=False)
    status = Column(Enum(SyncStatus), default=SyncStatus.PENDING)
    records_processed = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class FilingPackage(Base):
    __tablename__ = "filing_packages"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    month = Column(String, nullable=False, index=True)
    status = Column(Enum(FilingPackageStatus), default=FilingPackageStatus.DRAFT, index=True)
    sections = Column(JSON, nullable=True)
    validation = Column(JSON, nullable=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    approved_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    filed_at = Column(DateTime(timezone=True), nullable=True)

    approvals = relationship("FilingApproval", back_populates="package")


class FilingApproval(Base):
    __tablename__ = "filing_approvals"

    id = Column(String, primary_key=True, default=gen_uuid)
    package_id = Column(String, ForeignKey("filing_packages.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    status = Column(Enum(ApprovalStatus), nullable=False)
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    package = relationship("FilingPackage", back_populates="approvals")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    event_type = Column(String, nullable=False, index=True)
    source_type = Column(String, nullable=True, index=True)
    source_id = Column(String, nullable=True, index=True)
    actor_id = Column(String, ForeignKey("users.id"), nullable=True)
    action = Column(String, nullable=False)
    before_state = Column(JSON, nullable=True)
    after_state = Column(JSON, nullable=True)
    context_data = Column(JSON, nullable=True)
    immutable_hash = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=True)
    resource_id = Column(String, nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String, nullable=True)
    request_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    key_prefix = Column(String, nullable=False)
    key_hash = Column(String, nullable=False)
    name = Column(String, nullable=False)
    scopes = Column(JSON, nullable=True)
    rate_limit = Column(Integer, default=60)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    enabled = Column(Boolean, default=True)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WebhookSubscription(Base):
    __tablename__ = "webhook_subscriptions"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    url = Column(String, nullable=False)
    events = Column(JSON, nullable=False)
    secret = Column(String, nullable=True)
    enabled = Column(Boolean, default=True)
    last_delivery_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    subscription_id = Column(String, ForeignKey("webhook_subscriptions.id"), nullable=True)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=True)
    status = Column(String, default="pending")
    response_code = Column(Integer, nullable=True)
    response_body = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    api_key_id = Column(String, ForeignKey("api_keys.id"), nullable=True)
    endpoint = Column(String, nullable=False)
    method = Column(String, nullable=False)
    status_code = Column(Integer, nullable=True)
    ip_address = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CustomRule(Base):
    __tablename__ = "custom_rules"

    id = Column(String, primary_key=True, default=gen_uuid)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    rule_type = Column(String, nullable=False)
    enabled = Column(Boolean, default=True)
    severity = Column(String, default="medium")
    conditions = Column(JSON, nullable=False)
    actions = Column(JSON, nullable=True)
    priority = Column(Integer, default=100)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class PartnerOrg(Base):
    __tablename__ = "partner_orgs"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    contact_email = Column(String, nullable=True)
    contact_phone = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class PartnerUser(Base):
    __tablename__ = "partner_users"

    id = Column(String, primary_key=True, default=gen_uuid)
    partner_org_id = Column(String, ForeignKey("partner_orgs.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    role = Column(String, default="viewer")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ClientRelationship(Base):
    __tablename__ = "client_relationships"

    id = Column(String, primary_key=True, default=gen_uuid)
    partner_org_id = Column(String, ForeignKey("partner_orgs.id"), nullable=False, index=True)
    client_org_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    access_level = Column(String, default="readonly")
    active = Column(Boolean, default=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class MarketplaceApp(Base):
    __tablename__ = "marketplace_apps"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    provider = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    auth_type = Column(String, default="api_key")
    config_schema = Column(JSON, nullable=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class IndustryBenchmark(Base):
    __tablename__ = "industry_benchmarks"

    id = Column(String, primary_key=True, default=gen_uuid)
    benchmark_type = Column(String, nullable=False, index=True)
    sector = Column(String, nullable=True, index=True)
    period = Column(String, nullable=False)
    average_score = Column(Float, default=0.0)
    median_score = Column(Float, default=0.0)
    sample_size = Column(Integer, default=0)
    percentile_25 = Column(Float, nullable=True)
    percentile_75 = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
