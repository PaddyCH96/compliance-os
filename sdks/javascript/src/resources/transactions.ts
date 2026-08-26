import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface Transaction {
  id: string;
  type: "credit" | "debit" | "transfer" | "wire" | "ach";
  status: "pending" | "processing" | "completed" | "failed" | "flagged";
  amount: number;
  currency: string;
  originator: Party;
  beneficiary: Party;
  risk_score: number | null;
  risk_factors: string[];
  created_at: string;
  updated_at: string;
  metadata: Record<string, unknown>;
}

export interface Party {
  name: string;
  country: string;
  account_id?: string;
  entity_type?: string;
}

export interface TransactionFilters extends PaginationParams {
  status?: Transaction["status"];
  type?: Transaction["type"];
  min_amount?: number;
  max_amount?: number;
  currency?: string;
  date_from?: string;
  date_to?: string;
  search?: string;
}

export interface TransactionTimelineEvent {
  id: string;
  event_type: string;
  description: string;
  timestamp: string;
  actor: string;
  metadata: Record<string, unknown>;
}

export interface RiskAssessment {
  transaction_id: string;
  risk_score: number;
  risk_level: "low" | "medium" | "high" | "critical";
  risk_factors: RiskFactor[];
  assessed_at: string;
}

export interface RiskFactor {
  factor: string;
  score: number;
  description: string;
  weight: number;
}

export class TransactionsResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: TransactionFilters
  ): Promise<PaginatedResponse<Transaction>> {
    return this.http.request<PaginatedResponse<Transaction>>({
      method: "GET",
      path: "/v1/transactions",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<Transaction> {
    return this.http.request<Transaction>({
      method: "GET",
      path: `/v1/transactions/${id}`,
    });
  }

  async create(
    data: Omit<Transaction, "id" | "created_at" | "updated_at" | "risk_score" | "risk_factors">
  ): Promise<Transaction> {
    return this.http.request<Transaction>({
      method: "POST",
      path: "/v1/transactions",
      body: data,
    });
  }

  async update(
    id: string,
    data: Partial<Transaction>
  ): Promise<Transaction> {
    return this.http.request<Transaction>({
      method: "PATCH",
      path: `/v1/transactions/${id}`,
      body: data,
    });
  }

  async delete(id: string): Promise<void> {
    return this.http.request<void>({
      method: "DELETE",
      path: `/v1/transactions/${id}`,
    });
  }

  async getTimeline(id: string): Promise<TransactionTimelineEvent[]> {
    return this.http.request<TransactionTimelineEvent[]>({
      method: "GET",
      path: `/v1/transactions/${id}/timeline`,
    });
  }

  async getRiskAssessment(id: string): Promise<RiskAssessment> {
    return this.http.request<RiskAssessment>({
      method: "GET",
      path: `/v1/transactions/${id}/risk-assessment`,
    });
  }
}
