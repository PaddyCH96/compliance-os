import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface Filing {
  id: string;
  type: "sars" | "ctrs" | "ctr" | "fincen_8300" | "custom";
  status: "draft" | "submitted" | "accepted" | "rejected" | "amended";
  jurisdiction: string;
  entity_id: string;
  entity_type: "individual" | "organization";
  transaction_ids: string[];
  filing_data: Record<string, unknown>;
  submitted_at: string | null;
  accepted_at: string | null;
  rejection_reason: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface FilingFilters extends PaginationParams {
  type?: Filing["type"];
  status?: Filing["status"];
  jurisdiction?: string;
  entity_id?: string;
  date_from?: string;
  date_to?: string;
}

export interface FilingTemplate {
  id: string;
  type: Filing["type"];
  name: string;
  description: string;
  fields: FilingField[];
  jurisdiction: string;
  version: string;
}

export interface FilingField {
  name: string;
  label: string;
  type: "text" | "number" | "date" | "select" | "boolean" | "array" | "object";
  required: boolean;
  description: string;
  options?: string[];
}

export interface FilingValidationResult {
  valid: boolean;
  errors: FilingValidationError[];
  warnings: FilingValidationWarning[];
}

export interface FilingValidationError {
  field: string;
  message: string;
  code: string;
}

export interface FilingValidationWarning {
  field: string;
  message: string;
}

export class FilingResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: FilingFilters
  ): Promise<PaginatedResponse<Filing>> {
    return this.http.request<PaginatedResponse<Filing>>({
      method: "GET",
      path: "/v1/filings",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<Filing> {
    return this.http.request<Filing>({
      method: "GET",
      path: `/v1/filings/${id}`,
    });
  }

  async create(
    data: Omit<Filing, "id" | "submitted_at" | "accepted_at" | "rejection_reason" | "created_at" | "updated_at">
  ): Promise<Filing> {
    return this.http.request<Filing>({
      method: "POST",
      path: "/v1/filings",
      body: data,
    });
  }

  async update(id: string, data: Partial<Filing>): Promise<Filing> {
    return this.http.request<Filing>({
      method: "PATCH",
      path: `/v1/filings/${id}`,
      body: data,
    });
  }

  async validate(id: string): Promise<FilingValidationResult> {
    return this.http.request<FilingValidationResult>({
      method: "POST",
      path: `/v1/filings/${id}/validate`,
    });
  }

  async submit(id: string): Promise<Filing> {
    return this.http.request<Filing>({
      method: "POST",
      path: `/v1/filings/${id}/submit`,
    });
  }

  async getTemplates(): Promise<FilingTemplate[]> {
    return this.http.request<FilingTemplate[]>({
      method: "GET",
      path: "/v1/filings/templates",
    });
  }

  async getTemplate(id: string): Promise<FilingTemplate> {
    return this.http.request<FilingTemplate>({
      method: "GET",
      path: `/v1/filings/templates/${id}`,
    });
  }

  async download(id: string): Promise<{ url: string }> {
    return this.http.request<{ url: string }>({
      method: "GET",
      path: `/v1/filings/${id}/download`,
    });
  }
}
