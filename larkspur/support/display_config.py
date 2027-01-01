"""Display settings of the support desk screens."""

PAGE_TITLE = "Larkspur Support"
DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "de", "fr", "nl", "es")
DATE_FORMAT = "%d %b %Y"
TIME_FORMAT = "%H:%M"

ROWS_PER_PAGE = 25
REFRESH_INTERVAL_SECONDS = 30

CUSTOMER_COLUMNS = ("full_name", "email", "kyc_status", "created_at")
ACCOUNT_COLUMNS = ("iban", "currency", "balance", "status")
CARD_COLUMNS = ("masked_pan", "expiry_month", "expiry_year", "status")

KYC_STATUS_LABELS = {
    "pending": "Waiting for documents",
    "verified": "Verified",
    "rejected": "Rejected",
}

CARD_STATUS_LABELS = {
    "active": "Active",
    "blocked": "Blocked",
    "expired": "Expired",
}

STATUS_COLORS = {
    "pending": "#b7791f",
    "verified": "#2f855a",
    "rejected": "#c53030",
    "active": "#2f855a",
    "blocked": "#c53030",
    "expired": "#718096",
}
