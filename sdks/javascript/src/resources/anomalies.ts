import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface Anomaly {
  id: string;
  type:
    | "suspicious_transaction"
    | "structuring"
    | "velocity_breach"
    | "unusual_pattern"
    | "sanctions_match"
    | "pep_match"
    | "adverse_media"
    | "custom";
  severity: "low" | "medium" | "high" | "critical";
  status: "open" | "investigating" | "resolved" | "dismissed";
  title: string;
  description: string;
  entity_type: "individual" | "organization" | "transaction";
  entity_id: string;
  evidence: AnomalyEvidence[];
  assigned_to: string | null;
  resolution_notes: string | null;
  detected_at: string;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AnomalyEvidence {
  type: string;
  description: string;
  data: Record<string, unknown>;
  confidence: number;
}

export interface AnomalyFilters extends PaginationParams {
  type?: Anomaly["type"];
  severity?: Anomaly["severity"];
  status?: Anomaly["status"];
  entity_type?: Anomaly["entity_type"];
  entity_id?: string;
  assigned_to?: string;
  date_from?: string;
  date_to?: string;
}

export interface AnomalyResolution {
  status: "resolved" | "dismissed";
  resolution_notes: string;
}

export class AnomaliesResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: AnomalyFilters
  ): Promise<PaginatedResponse<Anomaly>> {
    return this.http.request<PaginatedResponse<Anomaly>>({
      method: "GET",
      path: "/v1/anomalies",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<Anomaly> {
    return this.http.request<Anomaly>({
      method: "GET",
      path: `/v1/anomalies/${id}`,
    });
  }

  async update(
    id: string,
    data: Partial<Anomaly>
  ): Promise<Anomaly> {
    return this.http.request<Anomaly>({
      method: "PATCH",
      path: `/v1/anomalies/${id}`,
      body: data,
    });
  }

  async resolve(id: string, resolution: AnomalyResolution): Promise<Anomaly> {
    return this.http.request<Anomaly>({
      method: "POST",
      path: `/v1/anomalies/${id}/resolve`,
      body: resolution,
    });
  }

  async assign(id: string, assignee: string): Promise<Anomaly> {
    return this.http.request<Anomaly>({
      method: "POST",
      path: `/v1/anomalies/${id}/assign`,
      body: { assigned_to: assignee },
    });
  }

  async getStats(): Promise<AnomalyStats> {
    return this.http.request<AnomalyStats>({
      method: "GET",
      path: "/v1/anomalies/stats",
    });
  }
}

export interface AnomalyStats {
  total: number;
  open: number;
  investigating: number;
  resolved: number;
  dismissed: number;
  by_severity: Record<Anomaly["severity"], number>;
  by_type: Record<Anomaly["type"], number>;
}
