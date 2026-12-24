"""Constants for the WiFi Survey integration."""

DOMAIN = "wifi_survey"

CONF_URL = "url"
CONF_ACCESS_KEY = "access_key"

# The app listens on port 8099 inside its container (ingress). Home Assistant reaches it on the
# internal Supervisor network by the app's host name: slug with "_" replaced by "-".
# 687b7227 = repository https://github.com/unpaved028/ha-wifi-survey, local = app copied to /addons.
CANDIDATE_URLS = (
    "http://687b7227-wifi-survey:8099",
    "http://local-wifi-survey:8099",
)

SCAN_INTERVAL_MINUTES = 15

SERVICE_START_MEASUREMENT = "start_measurement"
ATTR_SCAN = "scan"
