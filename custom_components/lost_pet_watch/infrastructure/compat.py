"""Keep feature differences at the HA boundary, rather than throughout the domain."""

from __future__ import annotations

import inspect
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from ..const import DOMAIN, PLATFORMS


def platforms() -> list[str]:
    # Before 2023.7, the image component manages uploads, not image entities.
    return PLATFORMS + (["image"] if (MAJOR_VERSION, MINOR_VERSION) >= (2023, 7) else [])


def coordinator_options(entry: ConfigEntry) -> dict[str, Any]:
    return (
        {"config_entry": entry}
        if "config_entry" in inspect.signature(DataUpdateCoordinator.__init__).parameters
        else {}
    )


async def forward_platforms(hass: HomeAssistant, entry: ConfigEntry) -> None:
    if hasattr(hass.config_entries, "async_forward_entry_setups"):
        await hass.config_entries.async_forward_entry_setups(entry, platforms())
    else:
        import asyncio

        await asyncio.gather(
            *(
                hass.config_entries.async_forward_entry_setup(entry, platform)
                for platform in platforms()
            )
        )


def set_runtime(hass: HomeAssistant, entry: ConfigEntry, runtime: Any) -> None:
    hass.data[DOMAIN][entry.entry_id] = runtime
    # The class annotation is present even before this optional attribute is initialized.
    if "runtime_data" in getattr(ConfigEntry, "__annotations__", {}):
        entry.runtime_data = runtime


def runtime(hass: HomeAssistant, entry: ConfigEntry) -> Any:
    return hass.data[DOMAIN][entry.entry_id]
