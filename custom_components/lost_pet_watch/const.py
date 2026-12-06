"""Integration identifiers and conservative polling defaults."""

DOMAIN = "lost_pet_watch"
LEGACY_DOMAIN = "tasso_tierregister"
LEGACY_ENTRY_ID = "_lost_pet_watch_legacy_entry_id"
DEFAULT_INTERVAL = 6
DEFAULT_RADIUS = 20
DEFAULT_AGE = 90
DEFAULT_MAX_PAGES = 100
EVENT_NEW_REPORT = DOMAIN + "_new_report"
LEGACY_EVENT_NEW_REPORT = LEGACY_DOMAIN + "_new_report"
EVENT_ACTION_RESULT = DOMAIN + "_action_result"
LEGACY_EVENT_ACTION_RESULT = LEGACY_DOMAIN + "_action_result"
PLATFORMS = ["sensor", "geo_location"]
