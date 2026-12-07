"""Integration identifiers and conservative polling defaults."""

INTEGRATION_NAME = "TASSO Lost Pet Watch"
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

_PREVIOUS_ENTRY_TITLE_PREFIXES = (
    "Lost Pet Watch · ",
    "TASSO e.V. Tierregister · ",
    "TASSO Tierregister · ",
    "TASSO e.V. · ",
)
_PREVIOUS_ENTRY_TITLES = {"Lost Pet Watch", "TASSO e.V.", "TASSO e.V. Tierregister"}


def unbrand_entry_title(title: str) -> str:
    """Remove a previous integration brand from a config-entry title."""
    value = title.strip()
    if value in _PREVIOUS_ENTRY_TITLES or value == INTEGRATION_NAME:
        return ""
    if value.startswith(INTEGRATION_NAME + " · "):
        return value.removeprefix(INTEGRATION_NAME + " · ")
    for prefix in _PREVIOUS_ENTRY_TITLE_PREFIXES:
        if value.startswith(prefix):
            return value.removeprefix(prefix)
    return value


def normalize_entry_title(title: str) -> str:
    """Return a config-entry title with the current integration name."""
    location = unbrand_entry_title(title)
    return f"{INTEGRATION_NAME} · {location}" if location else INTEGRATION_NAME
