from pydantic import BaseModel, ConfigDict, EmailStr, field_validator
from typing import List, Optional, Any
from datetime import datetime


# --- Auth ---
class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    org_name: str
    org_gstin: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    role: str
    org_id: str

    model_config = ConfigDict(from_attributes=True)

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


# --- Organization ---
class OrganizationResponse(BaseModel):
    id: str
    name: str
    gstin: Optional[str] = None
    email: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# --- Anomaly ---
class AnomalyBase(BaseModel):
    description: str
    rule_id: str
    severity: str = "medium"
    remediation_suggestion: Optional[str] = None

class AnomalyResponse(AnomalyBase):
    id: str
    transaction_id: str
    resolved: bool
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# --- Transaction ---
class LineItem(BaseModel):
    description: Optional[str] = None
    quantity: Optional[float] = None
    rate: Optional[float] = None
    tax_rate: Optional[float] = None
    amount: Optional[float] = None
    hsn_sac: Optional[str] = None

class TransactionBase(BaseModel):
    transaction_type: str
    classification: Optional[str] = None
    date: Optional[datetime] = None
    vendor_name: Optional[str] = None
    gstin: Optional[str] = None
    invoice_no: Optional[str] = None
    total_amount: float = 0.0
    gst_amount: float = 0.0
    cgst_amount: float = 0.0
    sgst_amount: float = 0.0
    igst_amount: float = 0.0
    line_items: Optional[List[LineItem]] = None
    place_of_supply: Optional[str] = None
    extraction_confidence: float = 0.0
    hsn_sac_code: Optional[str] = None

class TransactionResponse(TransactionBase):
    id: str
    document_id: str
    org_id: str
    anomalies: List[AnomalyResponse] = []

    model_config = ConfigDict(from_attributes=True)


# --- Document ---
class DocumentBase(BaseModel):
    filename: str
    status: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None

class DocumentResponse(DocumentBase):
    id: str
    org_id: str
    uploaded_by: Optional[str] = None
    uploaded_at: Optional[datetime] = None
    error_message: Optional[str] = None
    transactions: List[TransactionResponse] = []

    model_config = ConfigDict(from_attributes=True)

class DocumentListResponse(BaseModel):
    id: str
    filename: str
    status: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    uploaded_at: Optional[datetime] = None
    transaction_count: int = 0

    model_config = ConfigDict(from_attributes=True)


# --- Summary ---
class SummaryResponse(BaseModel):
    month: str
    total_sales: float
    total_input_tax_credit: float
    net_payable_gst: float
    transaction_count: int
    compliance_score: int
    gstr1: Optional[dict] = None


# --- Reconciliation ---
class ReconciliationUploadResponse(BaseModel):
    id: str
    filename: str
    total_transactions: int
    total_deposits: float
    total_withdrawals: float

    model_config = ConfigDict(from_attributes=True)

class ReconciliationDetailResponse(BaseModel):
    id: str
    filename: str
    statement_month: Optional[str] = None
    total_matched: int
    total_unmatched: int
    reconciliation_score: float
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class BankTransactionResponse(BaseModel):
    id: str
    date: Optional[datetime] = None
    description: Optional[str] = None
    reference: Optional[str] = None
    withdrawal: float = 0.0
    deposit: float = 0.0
    matched_transaction_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# --- Jobs ---
class JobResponse(BaseModel):
    job_id: str
    document_id: Optional[str] = None
    status: str
    error_message: Optional[str] = None


# --- Health ---
class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    uptime: Optional[float] = None
