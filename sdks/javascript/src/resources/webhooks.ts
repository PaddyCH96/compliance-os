import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface Webhook {
  id: string;
  url: string;
  events: WebhookEvent[];
  status: "active" | "inactive" | "failed";
  secret: string;
  description: string;
  created_at: string;
  updated_at: string;
}

export type WebhookEvent =
  | "transaction.created"
  | "transaction.updated"
  | "transaction.flagged"
  | "document.processed"
  | "anomaly.detected"
  | "anomaly.resolved"
  | "risk.profile.updated"
  | "filing.submitted"
  | "filing.accepted"
  | "filing.rejected"
  | "vendor.onboarding.completed"
  | "vendor.alert.triggered";

export interface WebhookFilters extends PaginationParams {
  status?: Webhook["status"];
  events?: WebhookEvent[];
}

export interface WebhookCreateRequest {
  url: string;
  events: WebhookEvent[];
  description?: string;
  secret?: string;
}

export interface WebhookDelivery {
  id: string;
  webhook_id: string;
  event: WebhookEvent;
  status: "success" | "failed" | "pending";
  request_body: Record<string, unknown>;
  response_status: number | null;
  response_body: string | null;
  attempts: number;
  next_retry_at: string | null;
  created_at: string;
}

export interface WebhookDeliveryFilters extends PaginationParams {
  status?: WebhookDelivery["status"];
  event?: WebhookEvent;
  date_from?: string;
  date_to?: string;
}

export class WebhooksResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: WebhookFilters
  ): Promise<PaginatedResponse<Webhook>> {
    return this.http.request<PaginatedResponse<Webhook>>({
      method: "GET",
      path: "/v1/webhooks",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<Webhook> {
    return this.http.request<Webhook>({
      method: "GET",
      path: `/v1/webhooks/${id}`,
    });
  }

  async create(request: WebhookCreateRequest): Promise<Webhook> {
    return this.http.request<Webhook>({
      method: "POST",
      path: "/v1/webhooks",
      body: request,
    });
  }

  async update(id: string, data: Partial<Webhook>): Promise<Webhook> {
    return this.http.request<Webhook>({
      method: "PATCH",
      path: `/v1/webhooks/${id}`,
      body: data,
    });
  }

  async delete(id: string): Promise<void> {
    return this.http.request<void>({
      method: "DELETE",
      path: `/v1/webhooks/${id}`,
    });
  }

  async test(id: string): Promise<{ success: boolean; message: string }> {
    return this.http.request<{ success: boolean; message: string }>({
      method: "POST",
      path: `/v1/webhooks/${id}/test`,
    });
  }

  async getDeliveries(
    webhookId: string,
    filters?: WebhookDeliveryFilters
  ): Promise<PaginatedResponse<WebhookDelivery>> {
    return this.http.request<PaginatedResponse<WebhookDelivery>>({
      method: "GET",
      path: `/v1/webhooks/${webhookId}/deliveries`,
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async retryDelivery(deliveryId: string): Promise<WebhookDelivery> {
    return this.http.request<WebhookDelivery>({
      method: "POST",
      path: `/v1/webhooks/deliveries/${deliveryId}/retry`,
    });
  }

  async getEvents(): Promise<WebhookEvent[]> {
    return this.http.request<WebhookEvent[]>({
      method: "GET",
      path: "/v1/webhooks/events",
    });
  }
}
