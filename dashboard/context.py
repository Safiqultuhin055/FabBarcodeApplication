"""Template context processors — global branding & nav available everywhere."""
from barcodes.types import SUPPORTED_TYPES

NAV_ITEMS = [
    {"key": "dashboard", "label": "Dashboard", "icon": "grid-1x2-fill", "url": "dashboard:home"},
    {"key": "generate", "label": "Generate Barcode", "icon": "upc-scan", "url": "dashboard:generate"},
    {"key": "qr", "label": "QR Studio", "icon": "qr-code", "url": "dashboard:qr"},
    {"key": "qr_playground", "label": "QR Playground", "icon": "code-square", "url": "dashboard:qr_playground"},
    {"key": "qr_history", "label": "QR History", "icon": "clock-history", "url": "dashboard:qr_history"},
    {"key": "qr_analytics", "label": "QR Analytics", "icon": "bar-chart-line", "url": "dashboard:qr_analytics"},
    {"key": "history", "label": "Barcode History", "icon": "clock-history", "url": "dashboard:history"},
    {"key": "analytics", "label": "Analytics", "icon": "graph-up", "url": "dashboard:analytics"},
    {"key": "playground", "label": "API Playground", "icon": "terminal", "url": "dashboard:playground"},
    {"key": "users", "label": "Users", "icon": "people-fill", "url": "dashboard:users"},
    {"key": "apikeys", "label": "API Keys", "icon": "key-fill", "url": "dashboard:apikeys"},
    {"key": "logs", "label": "API Logs", "icon": "list-columns-reverse", "url": "dashboard:logs"},
    {"key": "errors", "label": "Error Logs", "icon": "exclamation-octagon", "url": "dashboard:errors"},
    {"key": "activity", "label": "Activity Timeline", "icon": "activity", "url": "dashboard:activity"},
    {"key": "docs", "label": "Swagger Docs", "icon": "file-earmark-code", "url": "dashboard:docs"},
    {"key": "settings", "label": "Settings", "icon": "gear-fill", "url": "dashboard:settings"},
    {"key": "profile", "label": "Profile", "icon": "person-circle", "url": "dashboard:profile"},
]


def branding(request):
    return {
        "BRAND_NAME": "Barcode Cloud API",
        "BRAND_SHORT": "Barcode API",
        "BRAND_TAGLINE": "Enterprise Barcode Generation Platform",
        "NAV_ITEMS": NAV_ITEMS,
        "SUPPORTED_TYPES": SUPPORTED_TYPES,
        "APP_VERSION": "1.0.0",
    }
