"""Contracts for the search monitor's external dependencies."""

from __future__ import annotations

from datetime import date
from typing import Any, Optional, Protocol

from aiotasso_tierregister import MissingPetReport, SearchFilter, SearchSnapshot


class Gateway(Protocol):
    async def search_missing_pets(
        self, filters: SearchFilter, *, max_pages: int, today: Optional[date] = None
    ) -> SearchSnapshot:
        """Retrieve a search window."""

    async def get_report(self, snr: str) -> MissingPetReport:
        """Retrieve an enriched profile."""


class History(Protocol):
    async def load(self) -> dict[str, Any]:
        """Load the last known notice identifiers."""

    async def save(self, data: dict[str, Any]) -> None:
        """Persist a successful baseline."""
