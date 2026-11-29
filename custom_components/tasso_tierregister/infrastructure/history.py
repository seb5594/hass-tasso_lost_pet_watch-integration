"""Versioned local storage containing only identifiers and last-seen dates."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN


class HistoryStore:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}")

    async def load(self) -> dict[str, Any]:
        value = await self._store.async_load()
        return value if isinstance(value, dict) else {}

    async def save(self, data: dict[str, Any]) -> None:
        await self._store.async_save(data)

    async def remove(self) -> None:
        await self._store.async_remove()
