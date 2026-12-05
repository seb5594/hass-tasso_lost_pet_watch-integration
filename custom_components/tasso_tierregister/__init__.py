"""Compose the integration for TASSO e.V. using HA's shared HTTP session."""

from aiotasso_tierregister import TassoClient
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .application.monitor import SearchMonitor
from .cards import async_register_card
from .const import DOMAIN
from .coordinator import TassoCoordinator
from .devices import async_register_area_device, async_update_legacy_entry_title
from .domain.profile import SearchProfile
from .infrastructure.compat import forward_platforms, platforms, set_runtime
from .infrastructure.history import HistoryStore
from .services import async_register_services


async def async_setup_entry(hass, entry):
    """Load one independent search area."""
    async_update_legacy_entry_title(hass, entry)
    hass.data.setdefault(DOMAIN, {})
    await async_register_card(hass)
    client = TassoClient(async_get_clientsession(hass))
    profile = SearchProfile.from_mapping({**entry.data, **entry.options})
    monitor = SearchMonitor(client, HistoryStore(hass, entry.entry_id), profile)
    coordinator = TassoCoordinator(hass, entry, monitor)
    await coordinator.async_config_entry_first_refresh()
    set_runtime(hass, entry, coordinator)
    async_register_area_device(hass, entry)
    await forward_platforms(hass, entry)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    async_register_services(hass)
    return True


async def async_reload_entry(hass, entry):
    """Apply changed options, including a fresh baseline for changed searches."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    """Stop platform listeners and release this search's runtime."""
    if await hass.config_entries.async_unload_platforms(entry, platforms()):
        coordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.monitor.gateway.close()
        return True
    return False


async def async_remove_entry(hass, entry):
    """Remove persisted notice identifiers when a search is deleted."""
    await HistoryStore(hass, entry.entry_id).remove()
