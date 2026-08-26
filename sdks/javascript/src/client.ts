import { Authenticator, AuthConfig } from "./auth";
import { HttpClient } from "./http";
import { TransactionsResource } from "./resources/transactions";
import { DocumentsResource } from "./resources/documents";
import { RiskResource } from "./resources/risk";
import { AnomaliesResource } from "./resources/anomalies";
import { CopilotResource } from "./resources/copilot";
import { FilingResource } from "./resources/filing";
import { WebhooksResource } from "./resources/webhooks";
import { VendorsResource } from "./resources/vendors";
import { ReconciliationResource } from "./resources/reconciliation";
import { ApiKeysResource } from "./resources/api-keys";

export interface ComplianceOSConfig {
  apiKey: string;
  baseUrl?: string;
  fetch?: typeof globalThis.fetch;
}

const DEFAULT_BASE_URL = "https://api.complianceos.io";

export class ComplianceOS {
  private readonly httpClient: HttpClient;

  public readonly transactions: TransactionsResource;
  public readonly documents: DocumentsResource;
  public readonly risk: RiskResource;
  public readonly anomalies: AnomaliesResource;
  public readonly copilot: CopilotResource;
  public readonly filing: FilingResource;
  public readonly webhooks: WebhooksResource;
  public readonly vendors: VendorsResource;
  public readonly reconciliation: ReconciliationResource;
  public readonly apiKeys: ApiKeysResource;

  constructor(config: ComplianceOSConfig) {
    const authenticator = new Authenticator({ apiKey: config.apiKey });

    this.httpClient = new HttpClient(
      config.baseUrl || DEFAULT_BASE_URL,
      authenticator,
      config.fetch
    );

    this.transactions = new TransactionsResource(this.httpClient);
    this.documents = new DocumentsResource(this.httpClient);
    this.risk = new RiskResource(this.httpClient);
    this.anomalies = new AnomaliesResource(this.httpClient);
    this.copilot = new CopilotResource(this.httpClient);
    this.filing = new FilingResource(this.httpClient);
    this.webhooks = new WebhooksResource(this.httpClient);
    this.vendors = new VendorsResource(this.httpClient);
    this.reconciliation = new ReconciliationResource(this.httpClient);
    this.apiKeys = new ApiKeysResource(this.httpClient);
  }
}
