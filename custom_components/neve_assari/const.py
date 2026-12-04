"""Constants for the Neve Assari integration."""

DOMAIN = "neve_assari"

CONF_METERING_POINT = "metering_point"

BASE_URL = "https://assari.neve.fi"
CONSUMER_URL = f"{BASE_URL}/frontend-internal/consumer"
USER_DETAILS_URL = f"{BASE_URL}/api/user/details/consumer"
API_REFERER = f"{BASE_URL}/consumer/consumption"

SIGNAL_UPDATED = f"{DOMAIN}_updated"
USAGE_HOUR_URL = f"{BASE_URL}/frontend-internal/usage/electricity/hour"