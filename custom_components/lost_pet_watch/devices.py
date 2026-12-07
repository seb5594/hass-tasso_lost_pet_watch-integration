"""Group a search area and its public missing-pet notices in HA's device registry."""

import re
from typing import Any, cast

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from lost_pet_watch_api import MissingPetReport

from .const import INTEGRATION_NAME, normalize_entry_title, unbrand_entry_title
from .identity import device_identity

_LEGACY_TITLE = re.compile(r"TASSO -?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?")


def async_update_legacy_entry_title(hass, entry) -> None:
    """Normalize existing titles and resolve old coordinate-only titles when possible."""
    location = unbrand_entry_title(entry.title)
    if not _LEGACY_TITLE.fullmatch(location):
        title = normalize_entry_title(entry.title)
        if title != entry.title:
            hass.config_entries.async_update_entry(entry, title=title)
        return

    latitude = entry.data.get("latitude")
    longitude = entry.data.get("longitude")
    for zone in hass.states.async_all("zone"):
        zone_lat = zone.attributes.get("latitude")
        zone_lon = zone.attributes.get("longitude")
        if (
            isinstance(zone_lat, (int, float))
            and isinstance(zone_lon, (int, float))
            and isinstance(latitude, (int, float))
            and isinstance(longitude, (int, float))
            and abs(zone_lat - latitude) < 0.0001
            and abs(zone_lon - longitude) < 0.0001
        ):
            name = zone.name or zone.entity_id.removeprefix("zone.")
            place = entry.data.get("postal_code_or_city", "")
            title = f"{INTEGRATION_NAME} · {name}" + (f" · {place}" if place else "")
            if title != entry.title:
                hass.config_entries.async_update_entry(entry, title=title)
            return

    title = normalize_entry_title(entry.title)
    if title != entry.title:
        hass.config_entries.async_update_entry(entry, title=title)


def area_identifier(entry) -> tuple[str, str]:
    """Use the config entry as the stable parent device identity."""
    return device_identity(entry)


def pet_identifier(entry, snr: str) -> tuple[str, str]:
    """Keep the same notice separate in independently configured search areas."""
    domain, stable_id = device_identity(entry)
    return domain, f"{stable_id}:{snr}"


def area_device_info(entry) -> dict:
    """Describe the logical parent of all notices in one search area."""
    return {
        "identifiers": {area_identifier(entry)},
        "name": entry.title,
        "model": "Missing-pet search area",
    }


def pet_device_info(hass, entry, report: MissingPetReport) -> dict:
    """Associate every notice entity with its own child device."""
    identifier = pet_identifier(entry, report.snr)
    name = f"{report.name or report.species or 'Animal'} ({report.snr})"
    registry = dr.async_get(hass)
    if hasattr(registry, "async_get_or_create_child"):
        # HA 2026.8+ has actual lightweight child devices rather than via_device links.
        parent = cast(Any, registry).async_get_device_by_identifier(
            area_identifier(entry), entry.entry_id
        )
        if parent is not None:
            return {
                "identifiers": {identifier},
                "parent_device_id": parent.id,
                "name": name,
            }
    return {
        "identifiers": {identifier},
        "via_device": area_identifier(entry),
        "name": name,
        "model": "Public missing-pet notice",
        "configuration_url": report.detail_url,
    }


def async_register_area_device(hass, entry) -> None:
    """Create the parent before pet entities resolve their via_device link."""
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        **area_device_info(entry),
    )


def async_remove_pet_device_if_empty(hass, entry, snr: str) -> None:
    """Remove a notice device after its last sensor or map marker has gone."""
    registry = dr.async_get(hass)
    identifier = pet_identifier(entry, snr)
    if hasattr(registry, "async_get_child_device_by_identifier"):
        device = registry.async_get_child_device_by_identifier(identifier, entry.entry_id)
    else:
        device = registry.async_get_device({identifier})
    if device and not er.async_entries_for_device(er.async_get(hass), device.id, True):
        registry.async_remove_device(device.id)
