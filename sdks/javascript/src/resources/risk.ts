import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface RiskProfile {
  id: string;
  entity_type: "individual" | "organization";
  entity_id: string;
  overall_score: number;
  risk_level: "low" | "medium" | "high" | "critical";
  categories: RiskCategory[];
  last_assessed: string;
  created_at: string;
  updated_at: string;
}

export interface RiskCategory {
  name: string;
  score: number;
  weight: number;
  factors: RiskFactorDetail[];
}

export interface RiskFactorDetail {
  name: string;
  score: number;
  description: string;
  source: string;
  last_updated: string;
}

export interface RiskFilters extends PaginationParams {
  entity_type?: RiskProfile["entity_type"];
  risk_level?: RiskProfile["risk_level"];
  min_score?: number;
  max_score?: number;
  entity_id?: string;
}

export interface RiskAssessmentRequest {
  entity_type: "individual" | "organization";
  entity_id: string;
  categories?: string[];
}

export interface RiskAssessmentResult {
  id: string;
  profile_id: string;
  status: "processing" | "completed" | "failed";
  result: RiskProfile | null;
  requested_at: string;
  completed_at: string | null;
}

export interface RiskMonitoringConfig {
  id: string;
  entity_id: string;
  entity_type: string;
  enabled: boolean;
  threshold: number;
  notification_channels: string[];
  created_at: string;
  updated_at: string;
}

export class RiskResource {
  constructor(private readonly http: HttpClient) {}

  async listProfiles(
    filters?: RiskFilters
  ): Promise<PaginatedResponse<RiskProfile>> {
    return this.http.request<PaginatedResponse<RiskProfile>>({
      method: "GET",
      path: "/v1/risk/profiles",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async getProfile(id: string): Promise<RiskProfile> {
    return this.http.request<RiskProfile>({
      method: "GET",
      path: `/v1/risk/profiles/${id}`,
    });
  }

  async createProfile(
    data: Omit<RiskProfile, "id" | "created_at" | "updated_at" | "last_assessed">
  ): Promise<RiskProfile> {
    return this.http.request<RiskProfile>({
      method: "POST",
      path: "/v1/risk/profiles",
      body: data,
    });
  }

  async assess(
    request: RiskAssessmentRequest
  ): Promise<RiskAssessmentResult> {
    return this.http.request<RiskAssessmentResult>({
      method: "POST",
      path: "/v1/risk/assess",
      body: request,
    });
  }

  async getAssessment(id: string): Promise<RiskAssessmentResult> {
    return this.http.request<RiskAssessmentResult>({
      method: "GET",
      path: `/v1/risk/assessments/${id}`,
    });
  }

  async configureMonitoring(
    config: Omit<RiskMonitoringConfig, "id" | "created_at" | "updated_at">
  ): Promise<RiskMonitoringConfig> {
    return this.http.request<RiskMonitoringConfig>({
      method: "POST",
      path: "/v1/risk/monitoring",
      body: config,
    });
  }

  async getMonitoringConfig(
    entityId: string
  ): Promise<RiskMonitoringConfig> {
    return this.http.request<RiskMonitoringConfig>({
      method: "GET",
      path: `/v1/risk/monitoring/${entityId}`,
    });
  }

  async updateMonitoringConfig(
    entityId: string,
    config: Partial<RiskMonitoringConfig>
  ): Promise<RiskMonitoringConfig> {
    return this.http.request<RiskMonitoringConfig>({
      method: "PATCH",
      path: `/v1/risk/monitoring/${entityId}`,
      body: config,
    });
  }
}
