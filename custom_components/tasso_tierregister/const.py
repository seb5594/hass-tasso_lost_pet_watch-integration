"""Integration identifiers and conservative polling defaults."""

DOMAIN = "tasso_tierregister"
DEFAULT_INTERVAL = 6
DEFAULT_RADIUS = 20
DEFAULT_AGE = 90
DEFAULT_MAX_PAGES = 100
EVENT_NEW_REPORT = DOMAIN + "_new_report"
EVENT_ACTION_RESULT = DOMAIN + "_action_result"
PLATFORMS = ["sensor", "geo_location"]
