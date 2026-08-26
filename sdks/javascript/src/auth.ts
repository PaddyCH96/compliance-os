export interface AuthConfig {
  apiKey: string;
}

export class Authenticator {
  private readonly apiKey: string;

  constructor(config: AuthConfig) {
    if (!config.apiKey) {
      throw new Error("API key is required");
    }
    this.apiKey = config.apiKey;
  }

  applyAuthHeader(headers: Record<string, string>): Record<string, string> {
    return {
      ...headers,
      "X-API-Key": this.apiKey,
    };
  }

  getApiKey(): string {
    return this.apiKey;
  }
}
