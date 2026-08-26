import { Authenticator } from "./auth";
import {
  ComplianceOSError,
  AuthenticationError,
  RateLimitError,
  ValidationError,
  NotFoundError,
} from "./exceptions";

export interface HttpRequestOptions {
  method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  path: string;
  body?: unknown;
  params?: Record<string, string | number | boolean | undefined>;
  headers?: Record<string, string>;
}

export interface PaginationParams {
  page?: number;
  per_page?: number;
  sort_by?: string;
  sort_order?: "asc" | "desc";
}

export interface PaginatedResponse<T> {
  data: T[];
  meta: {
    total: number;
    page: number;
    per_page: number;
    total_pages: number;
  };
}

const MAX_RETRIES = 3;
const BASE_DELAY_MS = 1000;

export class HttpClient {
  private readonly baseUrl: string;
  private readonly authenticator: Authenticator;
  private readonly fetchFn: typeof fetch;

  constructor(
    baseUrl: string,
    authenticator: Authenticator,
    fetchFn: typeof fetch = globalThis.fetch
  ) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.authenticator = authenticator;
    this.fetchFn = fetchFn;
  }

  async request<T>(options: HttpRequestOptions): Promise<T> {
    const { method, path, body, params, headers: customHeaders } = options;
    let url = `${this.baseUrl}${path}`;

    if (params) {
      const searchParams = new URLSearchParams();
      for (const [key, value] of Object.entries(params)) {
        if (value !== undefined) {
          searchParams.set(key, String(value));
        }
      }
      const qs = searchParams.toString();
      if (qs) {
        url += `?${qs}`;
      }
    }

    let headers: Record<string, string> = {
      "Content-Type": "application/json",
      Accept: "application/json",
    };

    if (customHeaders) {
      headers = { ...headers, ...customHeaders };
    }

    headers = this.authenticator.applyAuthHeader(headers);

    let lastError: Error | undefined;

    for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
      try {
        const response = await this.fetchFn(url, {
          method,
          headers,
          body: body ? JSON.stringify(body) : undefined,
        });

        if (!response.ok) {
          await this.handleError(response);
        }

        if (response.status === 204) {
          return undefined as T;
        }

        return (await response.json()) as T;
      } catch (error) {
        lastError = error as Error;

        if (
          error instanceof RateLimitError &&
          attempt < MAX_RETRIES
        ) {
          const delay = this.calculateBackoff(attempt, error.retryAfter);
          await this.sleep(delay);
          continue;
        }

        throw error;
      }
    }

    throw lastError;
  }

  private calculateBackoff(attempt: number, retryAfter: number): number {
    return Math.max(retryAfter, BASE_DELAY_MS * Math.pow(2, attempt));
  }

  private sleep(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  private async handleError(response: Response): Promise<never> {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      body = null;
    }

    const message =
      (body as { message?: string })?.message ||
      `HTTP ${response.status}: ${response.statusText}`;

    switch (response.status) {
      case 401:
        throw new AuthenticationError(message, body);
      case 403: {
        const requiredScope =
          (body as { required_scope?: string })?.required_scope || "unknown";
        const error = new ValidationError({ scope: requiredScope }, body);
        throw error;
      }
      case 404:
        throw new NotFoundError(message, body);
      case 422:
        throw new ValidationError(body, body);
      case 429: {
        const retryAfter = Number(
          response.headers.get("Retry-After") || "60"
        );
        throw new RateLimitError(retryAfter, body);
      }
      default:
        throw new ComplianceOSError(message, response.status, body);
    }
  }
}
