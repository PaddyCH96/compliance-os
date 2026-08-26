import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface ApiKey {
  id: string;
  name: string;
  key_prefix: string;
  scopes: ApiKeyScope[];
  status: "active" | "revoked" | "expired";
  expires_at: string | null;
  last_used_at: string | null;
  created_at: string;
}

export type ApiKeyScope =
  | "transactions:read"
  | "transactions:write"
  | "documents:read"
  | "documents:write"
  | "risk:read"
  | "risk:write"
  | "anomalies:read"
  | "anomalies:write"
  | "copilot:read"
  | "copilot:write"
  | "filings:read"
  | "filings:write"
  | "webhooks:read"
  | "webhooks:write"
  | "vendors:read"
  | "vendors:write"
  | "reconciliation:read"
  | "reconciliation:write"
  | "api-keys:read"
  | "api-keys:write";

export interface ApiKeyFilters extends PaginationParams {
  status?: ApiKey["status"];
  scopes?: ApiKeyScope[];
}

export interface ApiKeyCreateRequest {
  name: string;
  scopes: ApiKeyScope[];
  expires_at?: string;
}

export interface ApiKeyCreateResponse {
  id: string;
  name: string;
  key: string;
  key_prefix: string;
  scopes: ApiKeyScope[];
  expires_at: string | null;
  created_at: string;
}

export interface ApiKeyRotateResponse {
  id: string;
  name: string;
  key: string;
  key_prefix: string;
  scopes: ApiKeyScope[];
  expires_at: string | null;
  created_at: string;
}

export class ApiKeysResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: ApiKeyFilters
  ): Promise<PaginatedResponse<ApiKey>> {
    return this.http.request<PaginatedResponse<ApiKey>>({
      method: "GET",
      path: "/v1/api-keys",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<ApiKey> {
    return this.http.request<ApiKey>({
      method: "GET",
      path: `/v1/api-keys/${id}`,
    });
  }

  async create(request: ApiKeyCreateRequest): Promise<ApiKeyCreateResponse> {
    return this.http.request<ApiKeyCreateResponse>({
      method: "POST",
      path: "/v1/api-keys",
      body: request,
    });
  }

  async rotate(id: string): Promise<ApiKeyRotateResponse> {
    return this.http.request<ApiKeyRotateResponse>({
      method: "POST",
      path: `/v1/api-keys/${id}/rotate`,
    });
  }

  async revoke(id: string): Promise<void> {
    return this.http.request<void>({
      method: "DELETE",
      path: `/v1/api-keys/${id}`,
    });
  }

  async getScopes(): Promise<ApiKeyScope[]> {
    return this.http.request<ApiKeyScope[]>({
      method: "GET",
      path: "/v1/api-keys/scopes",
    });
  }
}
