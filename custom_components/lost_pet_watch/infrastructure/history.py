"""Versioned local storage containing only identifiers and last-seen dates."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN, LEGACY_DOMAIN


class HistoryStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}")

    async def load(self) -> dict[str, Any]:
        value = await self._store.async_load()
        return value if isinstance(value, dict) else {}

    async def save(self, data: dict[str, Any]) -> None:
        await self._store.async_save(data)

    async def remove(self) -> None:
        await self._store.async_remove()

    async def async_import_legacy(self, legacy_entry_id: str) -> None:
        """Copy the old baseline before the old entry's removal hook deletes it."""
        if await self._store.async_load() is not None:
            return
        old_store: Store[dict[str, Any]] = Store(
            self._hass, 1, f"{LEGACY_DOMAIN}.{legacy_entry_id}"
        )
        value = await old_store.async_load()
        if isinstance(value, dict):
            await self._store.async_save(value)
