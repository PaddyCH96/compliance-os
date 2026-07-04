import logging
from typing import Optional
from sqlalchemy.orm import Session
from services.erp_integration_service import create_sync_config, list_configs

logger = logging.getLogger(__name__)


MARKETPLACE_PROVIDERS = {
    "shopify": {
        "name": "Shopify",
        "auth_type": "api_key",
        "config_schema": {
            "type": "object",
            "required": ["store_url", "access_token"],
            "properties": {
                "store_url": {"type": "string", "description": "Shopify store URL (e.g. mystore.myshopify.com)"},
                "access_token": {"type": "string", "description": "Shopify admin API access token"},
            },
        },
        "sync_options": {"sync_invoices": True, "sync_vendors": True},
    },
    "woocommerce": {
        "name": "WooCommerce",
        "auth_type": "api_key",
        "config_schema": {
            "type": "object",
            "required": ["store_url", "consumer_key", "consumer_secret"],
            "properties": {
                "store_url": {"type": "string", "description": "WooCommerce store URL"},
                "consumer_key": {"type": "string", "description": "WooCommerce REST API consumer key"},
                "consumer_secret": {"type": "string", "description": "WooCommerce REST API consumer secret"},
            },
        },
        "sync_options": {"sync_invoices": True, "sync_vendors": True},
    },
    "razorpay": {
        "name": "Razorpay",
        "auth_type": "api_key",
        "config_schema": {
            "type": "object",
            "required": ["api_key", "api_secret"],
            "properties": {
                "api_key": {"type": "string", "description": "Razorpay API key"},
                "api_secret": {"type": "string", "description": "Razorpay API secret"},
            },
        },
        "sync_options": {"sync_payments": True},
    },
    "zoho_books": {
        "name": "Zoho Books",
        "auth_type": "oauth2",
        "config_schema": {
            "type": "object",
            "required": ["client_id", "client_secret", "refresh_token", "organization_id"],
            "properties": {
                "client_id": {"type": "string"},
                "client_secret": {"type": "string"},
                "refresh_token": {"type": "string"},
                "organization_id": {"type": "string"},
            },
        },
        "sync_options": {"sync_invoices": True, "sync_vendors": True, "sync_payments": True},
    },
    "tally": {
        "name": "Tally Solutions",
        "auth_type": "basic",
        "config_schema": {
            "type": "object",
            "required": ["host", "port"],
            "properties": {
                "host": {"type": "string", "description": "Tally HTTP server host"},
                "port": {"type": "number", "description": "Tally HTTP server port (default 9000)"},
            },
        },
        "sync_options": {"sync_invoices": True, "sync_vendors": True},
    },
}


def list_available_apps() -> list[dict]:
    return [
        {
            "provider": k,
            "name": v["name"],
            "auth_type": v["auth_type"],
            "config_schema": v["config_schema"],
            "sync_options": v["sync_options"],
        }
        for k, v in MARKETPLACE_PROVIDERS.items()
    ]


def install_app(db: Session, org_id: str, provider: str, config: dict,
                sync_options: Optional[dict] = None) -> dict:
    if provider not in MARKETPLACE_PROVIDERS:
        raise ValueError(f"Unsupported provider: {provider}. Supported: {list(MARKETPLACE_PROVIDERS.keys())}")

    provider_info = MARKETPLACE_PROVIDERS[provider]
    effective_sync = sync_options or provider_info["sync_options"]

    return create_sync_config(db, org_id, provider, config, effective_sync)


def list_installed_apps(db: Session, org_id: str) -> list[dict]:
    configs = list_configs(db, org_id)
    for c in configs:
        provider_info = MARKETPLACE_PROVIDERS.get(c["erp_type"], {})
        c["app_name"] = provider_info.get("name", c["erp_type"])
        c["auth_type"] = provider_info.get("auth_type", "api_key")
    return configs


def get_app_guide(provider: str) -> Optional[dict]:
    guides = {
        "shopify": {
            "title": "Shopify Integration Guide",
            "steps": [
                "1. Create a private app in your Shopify admin",
                "2. Grant 'Read orders' and 'Read products' permissions",
                "3. Copy the Admin API access token",
                "4. Enter your store URL and token in ComplianceOS",
                "5. Orders will sync as SALE transactions automatically",
            ],
        },
        "woocommerce": {
            "title": "WooCommerce Integration Guide",
            "steps": [
                "1. Go to WooCommerce → Settings → Advanced → REST API",
                "2. Create a new API key with Read access",
                "3. Copy the Consumer Key and Consumer Secret",
                "4. Enter your store URL and keys in ComplianceOS",
                "5. Orders will sync as SALE transactions automatically",
            ],
        },
        "razorpay": {
            "title": "Razorpay Integration Guide",
            "steps": [
                "1. Go to Razorpay Dashboard → Settings → API Keys",
                "2. Generate a new API key pair",
                "3. Copy the Key ID and Key Secret",
                "4. Enter credentials in ComplianceOS",
                "5. Payments will sync as bank transactions for reconciliation",
            ],
        },
    }
    result = guides.get(provider)
    if result:
        result["provider"] = provider
    return result
