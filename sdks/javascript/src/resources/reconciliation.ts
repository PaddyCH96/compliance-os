import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface ReconciliationJob {
  id: string;
  status: "pending" | "processing" | "completed" | "failed" | "cancelled";
  type: "daily" | "weekly" | "monthly" | "on_demand";
  date_range: {
    from: string;
    to: string;
  };
  summary: ReconciliationSummary | null;
  discrepancies: ReconciliationDiscrepancy[];
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ReconciliationSummary {
  total_records: number;
  matched: number;
  unmatched: number;
  discrepancy_count: number;
  match_rate: number;
}

export interface ReconciliationDiscrepancy {
  id: string;
  type: "amount_mismatch" | "missing_record" | "duplicate_record" | "status_mismatch" | "date_mismatch";
  severity: "low" | "medium" | "high";
  source_record_id: string;
  target_record_id: string | null;
  source_system: string;
  target_system: string;
  field: string;
  source_value: unknown;
  target_value: unknown;
  resolution_status: "open" | "investigating" | "resolved" | "ignored";
  resolution_notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReconciliationFilters extends PaginationParams {
  status?: ReconciliationJob["status"];
  type?: ReconciliationJob["type"];
  date_from?: string;
  date_to?: string;
}

export interface ReconciliationDiscrepancyFilters extends PaginationParams {
  type?: ReconciliationDiscrepancy["type"];
  severity?: ReconciliationDiscrepancy["severity"];
  resolution_status?: ReconciliationDiscrepancy["resolution_status"];
}

export interface ReconciliationStartRequest {
  type: ReconciliationJob["type"];
  date_from: string;
  date_to: string;
  systems?: string[];
}

export interface ReconciliationResolution {
  resolution_status: "resolved" | "ignored";
  resolution_notes: string;
}

export class ReconciliationResource {
  constructor(private readonly http: HttpClient) {}

  async listJobs(
    filters?: ReconciliationFilters
  ): Promise<PaginatedResponse<ReconciliationJob>> {
    return this.http.request<PaginatedResponse<ReconciliationJob>>({
      method: "GET",
      path: "/v1/reconciliation/jobs",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async getJob(id: string): Promise<ReconciliationJob> {
    return this.http.request<ReconciliationJob>({
      method: "GET",
      path: `/v1/reconciliation/jobs/${id}`,
    });
  }

  async startJob(request: ReconciliationStartRequest): Promise<ReconciliationJob> {
    return this.http.request<ReconciliationJob>({
      method: "POST",
      path: "/v1/reconciliation/jobs",
      body: request,
    });
  }

  async cancelJob(id: string): Promise<ReconciliationJob> {
    return this.http.request<ReconciliationJob>({
      method: "POST",
      path: `/v1/reconciliation/jobs/${id}/cancel`,
    });
  }

  async getDiscrepancies(
    jobId: string,
    filters?: ReconciliationDiscrepancyFilters
  ): Promise<PaginatedResponse<ReconciliationDiscrepancy>> {
    return this.http.request<PaginatedResponse<ReconciliationDiscrepancy>>({
      method: "GET",
      path: `/v1/reconciliation/jobs/${jobId}/discrepancies`,
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async resolveDiscrepancy(
    jobId: string,
    discrepancyId: string,
    resolution: ReconciliationResolution
  ): Promise<ReconciliationDiscrepancy> {
    return this.http.request<ReconciliationDiscrepancy>({
      method: "POST",
      path: `/v1/reconciliation/jobs/${jobId}/discrepancies/${discrepancyId}/resolve`,
      body: resolution,
    });
  }

  async exportReport(
    jobId: string,
    format: "csv" | "json" | "pdf"
  ): Promise<{ url: string }> {
    return this.http.request<{ url: string }>({
      method: "GET",
      path: `/v1/reconciliation/jobs/${jobId}/export`,
      params: { format },
    });
  }
}
