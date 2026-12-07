"""Compose the integration for TASSO e.V. using HA's shared HTTP session."""

import logging

from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from lost_pet_watch_api import TassoClient

from .application.monitor import SearchMonitor
from .cards import async_register_card
from .const import DOMAIN, INTEGRATION_NAME, LEGACY_ENTRY_ID
from .coordinator import TassoCoordinator
from .devices import async_register_area_device, async_update_legacy_entry_title
from .domain.profile import SearchProfile
from .infrastructure.compat import forward_platforms, platforms, set_runtime
from .infrastructure.history import HistoryStore
from .migration import (
    async_cleanup_legacy_component,
    async_finish_migration,
    async_prepare_migration,
    async_rollback_migration,
)
from .services import async_register_services

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry):
    """Load one independent search area or import an existing TASSO entry."""
    legacy_id = entry.data.get(LEGACY_ENTRY_ID)
    legacy_entry = hass.config_entries.async_get_entry(legacy_id) if legacy_id else None
    migration = None
    coordinator = None
    runtime_registered = False
    try:
        if legacy_id:
            try:
                migration = await async_prepare_migration(hass, entry)
                legacy_entry = migration.entry if migration else None
            except RuntimeError as error:
                raise ConfigEntryNotReady(str(error)) from error

        async_update_legacy_entry_title(hass, entry)
        hass.data.setdefault(DOMAIN, {})
        await async_register_card(hass)
        client = TassoClient(async_get_clientsession(hass))
        profile = SearchProfile.from_mapping({**entry.data, **entry.options})
        monitor = SearchMonitor(client, HistoryStore(hass, entry.entry_id), profile)
        coordinator = TassoCoordinator(hass, entry, monitor)
        await coordinator.async_config_entry_first_refresh()
        set_runtime(hass, entry, coordinator)
        runtime_registered = True
        async_register_area_device(hass, entry)
        await forward_platforms(hass, entry)
        entry.async_on_unload(entry.add_update_listener(async_reload_entry))
        async_register_services(hass)
        if migration is not None:
            await async_finish_migration(hass, entry, migration)
        else:
            await async_cleanup_legacy_component(hass)
        return True
    except Exception:
        if runtime_registered:
            try:
                await hass.config_entries.async_unload_platforms(entry, platforms())
            except Exception:  # noqa: BLE001 - preserve the original setup failure
                _LOGGER.exception(
                    "Could not unload partially created %s entities", INTEGRATION_NAME
                )
            hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if coordinator is not None:
            close = getattr(coordinator.monitor.gateway, "close", None)
            if close is not None:
                await close()
        if legacy_entry is not None:
            try:
                await async_rollback_migration(
                    hass,
                    entry,
                    legacy_entry,
                    migration.entities if migration else (),
                )
            except Exception:  # noqa: BLE001 - keep the original setup failure visible
                _LOGGER.exception("Could not restore the old search after migration failed")
        raise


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
