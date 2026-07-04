# Integration Marketplace

## Connector Architecture

```
MarketplaceApp (registry)
       │
       ├── ConnectorAdapter (abstract)
       │       ├── ShopifyConnector
       │       ├── WooCommerceConnector
       │       ├── RazorpayConnector
       │       ├── ZohoBooksConnector (Phase 5)
       │       └── TallyConnector (Phase 5)
       │
       ├── ERPSyncConfig (per-org config)
       └── ERPSyncLog (sync history)
```

## Connector Interface

Each connector implements:
```python
class ConnectorAdapter:
    def authenticate(self, config: dict) -> bool
    def sync_invoices(self, since: str) -> SyncResult
    def sync_vendors(self) -> SyncResult
    def sync_payments(self, since: str) -> SyncResult
    def sync_orders(self, since: str) -> SyncResult  # ecommerce
    def webhook_handler(self, payload: dict) -> None
```

## Platform Connectors

### Shopify
- **Auth**: REST API with access token
- **Base**: `https://{store}.myshopify.com/admin/api/2024-01`
- **Endpoints**:
  - `GET /orders.json` — orders with financial data
  - `GET /products.json` — product catalog
  - `GET /payouts.json` — payment settlements
- **Sync**: Orders → Invoices (SALE transactions)

### WooCommerce
- **Auth**: Consumer key + Consumer secret (Basic Auth)
- **Base**: `https://{store}/wp-json/wc/v3`
- **Endpoints**:
  - `GET /orders` — sales orders
  - `GET /products` — product catalog
  - `GET /reports/sales` — sales summaries
- **Sync**: Orders → Invoices

### Razorpay
- **Auth**: API Key + Secret (Basic Auth)
- **Base**: `https://api.razorpay.com/v1`
- **Endpoints**:
  - `GET /payments` — payment transactions
  - `GET /settlements` — settlement data
  - `GET /invoices` — invoices created via Razorpay
- **Sync**: Payments → Bank transactions for reconciliation

## Marketplace App Model

### MarketplaceApp
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| name | string | App name |
| provider | string | shopify, woocommerce, razorpay, etc. |
| description | text | |
| icon_url | string | |
| auth_type | string | oauth2, api_key, basic |
| config_schema | JSON | JSON Schema for config UI |
| active | boolean | |
| created_at | datetime | |
