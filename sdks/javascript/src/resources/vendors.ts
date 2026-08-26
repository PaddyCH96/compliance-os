import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface Vendor {
  id: string;
  name: string;
  status: "pending" | "onboarding" | "active" | "suspended" | "terminated";
  category: string;
  country: string;
  risk_score: number | null;
  risk_level: "low" | "medium" | "high" | "critical" | null;
  compliance_status: ComplianceStatus;
  contact: VendorContact;
  documents: VendorDocument[];
  last_reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ComplianceStatus {
  kyc_completed: boolean;
  aml_screened: boolean;
  sanctions_cleared: boolean;
  pep_screened: boolean;
  adverse_media_cleared: boolean;
  documents_verified: boolean;
  overall_status: "compliant" | "non_compliant" | "pending_review";
}

export interface VendorContact {
  name: string;
  email: string;
  phone?: string;
  role?: string;
}

export interface VendorDocument {
  id: string;
  name: string;
  type: string;
  status: "pending" | "verified" | "rejected" | "expired";
  uploaded_at: string;
  expires_at: string | null;
}

export interface VendorFilters extends PaginationParams {
  status?: Vendor["status"];
  category?: string;
  country?: string;
  risk_level?: Vendor["risk_level"];
  compliance_status?: ComplianceStatus["overall_status"];
  search?: string;
}

export interface VendorOnboardingRequest {
  name: string;
  category: string;
  country: string;
  contact: VendorContact;
  documents?: VendorDocumentUpload[];
}

export interface VendorDocumentUpload {
  name: string;
  type: string;
  content: string;
}

export interface VendorScreeningResult {
  vendor_id: string;
  sanctions_matches: ScreeningMatch[];
  pep_matches: ScreeningMatch[];
  adverse_media_matches: ScreeningMatch[];
  risk_score: number;
  screened_at: string;
}

export interface ScreeningMatch {
  list: string;
  name: string;
  country: string;
  match_score: number;
  details: Record<string, unknown>;
}

export class VendorsResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: VendorFilters
  ): Promise<PaginatedResponse<Vendor>> {
    return this.http.request<PaginatedResponse<Vendor>>({
      method: "GET",
      path: "/v1/vendors",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<Vendor> {
    return this.http.request<Vendor>({
      method: "GET",
      path: `/v1/vendors/${id}`,
    });
  }

  async onboard(request: VendorOnboardingRequest): Promise<Vendor> {
    return this.http.request<Vendor>({
      method: "POST",
      path: "/v1/vendors/onboard",
      body: request,
    });
  }

  async update(id: string, data: Partial<Vendor>): Promise<Vendor> {
    return this.http.request<Vendor>({
      method: "PATCH",
      path: `/v1/vendors/${id}`,
      body: data,
    });
  }

  async terminate(id: string, reason: string): Promise<Vendor> {
    return this.http.request<Vendor>({
      method: "POST",
      path: `/v1/vendors/${id}/terminate`,
      body: { reason },
    });
  }

  async suspend(id: string, reason: string): Promise<Vendor> {
    return this.http.request<Vendor>({
      method: "POST",
      path: `/v1/vendors/${id}/suspend`,
      body: { reason },
    });
  }

  async screen(id: string): Promise<VendorScreeningResult> {
    return this.http.request<VendorScreeningResult>({
      method: "POST",
      path: `/v1/vendors/${id}/screen`,
    });
  }

  async getScreeningResult(id: string): Promise<VendorScreeningResult> {
    return this.http.request<VendorScreeningResult>({
      method: "GET",
      path: `/v1/vendors/${id}/screening`,
    });
  }

  async uploadDocument(
    vendorId: string,
    document: VendorDocumentUpload
  ): Promise<VendorDocument> {
    return this.http.request<VendorDocument>({
      method: "POST",
      path: `/v1/vendors/${vendorId}/documents`,
      body: document,
    });
  }
}
