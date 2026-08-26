import { HttpClient } from "../http";

export interface CopilotChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
}

export interface CopilotChatRequest {
  messages: CopilotChatMessage[];
  context?: CopilotContext;
  model?: string;
  temperature?: number;
  max_tokens?: number;
}

export interface CopilotContext {
  entity_id?: string;
  entity_type?: "individual" | "organization" | "transaction";
  regulation?: string;
  jurisdiction?: string;
}

export interface CopilotChatResponse {
  id: string;
  message: CopilotChatMessage;
  citations: CopilotCitation[];
  token_usage: TokenUsage;
}

export interface CopilotCitation {
  source: string;
  title: string;
  url: string;
  excerpt: string;
  relevance_score: number;
}

export interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface CopilotAnalysisRequest {
  query: string;
  entity_id?: string;
  entity_type?: "individual" | "organization" | "transaction";
  analysis_type?: "risk_summary" | "compliance_check" | "regulatory_review" | "custom";
}

export interface CopilotAnalysisResult {
  id: string;
  query: string;
  analysis_type: string;
  result: string;
  findings: CopilotFinding[];
  citations: CopilotCitation[];
  created_at: string;
}

export interface CopilotFinding {
  category: string;
  severity: "low" | "medium" | "high" | "critical";
  description: string;
  recommendation: string;
}

export class CopilotResource {
  constructor(private readonly http: HttpClient) {}

  async chat(request: CopilotChatRequest): Promise<CopilotChatResponse> {
    return this.http.request<CopilotChatResponse>({
      method: "POST",
      path: "/v1/copilot/chat",
      body: request,
    });
  }

  async analyze(request: CopilotAnalysisRequest): Promise<CopilotAnalysisResult> {
    return this.http.request<CopilotAnalysisResult>({
      method: "POST",
      path: "/v1/copilot/analyze",
      body: request,
    });
  }

  async getAnalysis(id: string): Promise<CopilotAnalysisResult> {
    return this.http.request<CopilotAnalysisResult>({
      method: "GET",
      path: `/v1/copilot/analyses/${id}`,
    });
  }

  async getSuggestions(entityId: string, entityType: string): Promise<CopilotFinding[]> {
    return this.http.request<CopilotFinding[]>({
      method: "GET",
      path: `/v1/copilot/suggestions`,
      params: { entity_id: entityId, entity_type: entityType },
    });
  }
}
