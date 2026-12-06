"""Export operational counts without coordinates, identifiers or notice text."""

from .infrastructure.compat import runtime


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = runtime(hass, entry)
    state = coordinator.data
    return {
        "last_update_success": coordinator.last_update_success,
        "interval_hours": coordinator.monitor.profile.interval_hours,
        "max_pages": coordinator.monitor.profile.max_pages,
        "matching_count": len(state.reports) if state else None,
        "source_total": state.source_total if state else None,
    }
