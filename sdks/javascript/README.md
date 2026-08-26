# @complianceos/sdk

Official ComplianceOS JavaScript/TypeScript SDK for interacting with the ComplianceOS API.

## Installation

```bash
npm install @complianceos/sdk
# or
yarn add @complianceos/sdk
# or
pnpm add @complianceos/sdk
```

## Quick Start

```typescript
import { ComplianceOS } from "@complianceos/sdk";

const client = new ComplianceOS({
  apiKey: process.env.COMPLIANCEOS_API_KEY,
});

// List transactions
const { data: transactions } = await client.transactions.list({
  status: "flagged",
  per_page: 10,
});

console.log(`Found ${transactions.length} flagged transactions`);
```

## TypeScript Usage

The SDK is written in TypeScript and provides full type definitions out of the box.

```typescript
import { ComplianceOS, Transaction, TransactionFilters } from "@complianceos/sdk";

const client = new ComplianceOS({
  apiKey: process.env.COMPLIANCEOS_API_KEY,
});

const filters: TransactionFilters = {
  type: "wire",
  min_amount: 10000,
  status: "completed",
  sort_by: "created_at",
  sort_order: "desc",
  per_page: 20,
};

const response = await client.transactions.list(filters);

response.data.forEach((tx: Transaction) => {
  console.log(`${tx.id}: ${tx.amount} ${tx.currency}`);
});
```

## Resources

### Transactions

```typescript
const transactions = await client.transactions.list({ status: "flagged" });
const transaction = await client.transactions.get("txn_123");
const timeline = await client.transactions.getTimeline("txn_123");
const risk = await client.transactions.getRiskAssessment("txn_123");
```

### Documents

```typescript
const documents = await client.documents.list({ type: "kyc" });
const document = await client.documents.upload({
  type: "kyc",
  name: "passport.pdf",
  mime_type: "application/pdf",
  content: fileBuffer,
});
const extracted = await client.documents.getExtractedData("doc_123");
```

### Risk

```typescript
const profiles = await client.risk.listProfiles({ risk_level: "high" });
const assessment = await client.risk.assess({
  entity_type: "individual",
  entity_id: "ent_123",
});
await client.risk.configureMonitoring({
  entity_id: "ent_123",
  entity_type: "individual",
  enabled: true,
  threshold: 75,
  notification_channels: ["email"],
});
```

### Anomalies

```typescript
const anomalies = await client.anomalies.list({ severity: "critical" });
await client.anomalies.resolve("ano_123", {
  status: "resolved",
  resolution_notes: "False positive verified",
});
const stats = await client.anomalies.getStats();
```

### Copilot

```typescript
const response = await client.copilot.chat({
  messages: [{ role: "user", content: "Summarize risk for entity ent_123" }],
  context: { entity_id: "ent_123", entity_type: "individual" },
});

const analysis = await client.copilot.analyze({
  query: "Check compliance status",
  entity_id: "ent_123",
  analysis_type: "compliance_check",
});
```

### Filing

```typescript
const filings = await client.filing.list({ type: "sars", status: "draft" });
const validation = await client.filing.validate("fil_123");
const templates = await client.filing.getTemplates();
await client.filing.submit("fil_123");
```

### Webhooks

```typescript
const webhook = await client.webhooks.create({
  url: "https://your-app.com/webhooks/complianceos",
  events: ["transaction.flagged", "anomaly.detected"],
});
await client.webhooks.test(webhook.id);
const deliveries = await client.webhooks.getDeliveries(webhook.id);
```

### Vendors

```typescript
const vendor = await client.vendors.onboard({
  name: "Acme Corp",
  category: "technology",
  country: "US",
  contact: { name: "Jane Doe", email: "jane@acme.com" },
});
const screening = await client.vendors.screen(vendor.id);
```

### Reconciliation

```typescript
const job = await client.reconciliation.startJob({
  type: "daily",
  date_from: "2024-01-01",
  date_to: "2024-01-31",
});
const discrepancies = await client.reconciliation.getDiscrepancies(job.id);
await client.reconciliation.exportReport(job.id, "csv");
```

### API Keys

```typescript
const keys = await client.apiKeys.list();
const newKey = await client.apiKeys.create({
  name: "Production Key",
  scopes: ["transactions:read", "documents:read"],
});
await client.apiKeys.rotate(newKey.id);
await client.apiKeys.revoke(newKey.id);
```

## Error Handling

```typescript
import {
  ComplianceOSError,
  AuthenticationError,
  RateLimitError,
  ScopeError,
} from "@complianceos/sdk";

try {
  await client.transactions.list();
} catch (error) {
  if (error instanceof AuthenticationError) {
    console.error("Invalid API key");
  } else if (error instanceof RateLimitError) {
    console.error(`Rate limited. Retry after ${error.retryAfter}s`);
  } else if (error instanceof ScopeError) {
    console.error(`Missing scope: ${error.requiredScope}`);
  } else if (error instanceof ComplianceOSError) {
    console.error(`API error ${error.statusCode}: ${error.message}`);
  }
}
```

## Configuration

```typescript
const client = new ComplianceOS({
  apiKey: "your-api-key",
  baseUrl: "https://api.complianceos.io", // optional, defaults to production
});
```

## License

MIT
