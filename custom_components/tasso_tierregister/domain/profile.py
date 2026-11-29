"""Validate configuration identically during setup and later option changes."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any

from aiotasso_tierregister import SearchFilter, Species, TassoValidationError


@dataclass(frozen=True)
class SearchProfile:
    filters: SearchFilter
    interval_hours: int
    max_pages: int
    persistent_notifications: bool
    notify_service: str
    notify_initial: bool

    @property
    def fingerprint(self) -> str:
        """Only query changes establish a new baseline; notification edits do not."""
        return hashlib.sha256(json.dumps(asdict(self.filters), sort_keys=True).encode()).hexdigest()

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> SearchProfile:
        interval, max_pages = int(data.get("interval_hours", 6)), int(data.get("max_pages", 100))
        age = int(data.get("max_age_days", 90))
        if interval < 1 or interval > 24 or max_pages < 1 or max_pages > 1000 or age < 0:
            raise TassoValidationError("Invalid interval, page budget or age limit")
        target = str(data.get("notify_service", "")).strip()
        if target and (
            not target.startswith("notify.")
            or len(target.split(".")) != 2
            or not target.split(".")[1].replace("_", "").isalnum()
        ):
            raise TassoValidationError(
                "Select a notify service, for example notify.mobile_app_phone"
            )
        filters = SearchFilter(
            latitude=float(data["latitude"]),
            longitude=float(data["longitude"]),
            radius_km=int(data.get("radius_km", 20)),
            postal_code_or_city=str(data.get("postal_code_or_city", "")),
            country=int(data.get("country", 1)),
            species=Species(data.get("species", "")),
            breed=str(data.get("breed", "")),
            sex=str(data.get("sex", "")),
            color=str(data.get("color", "")),
            require_image=bool(data.get("require_image", True)),
            require_location=bool(data.get("require_location", True)),
            include_without_coordinates=bool(data.get("include_without_coordinates", True)),
            with_chip=bool(data.get("with_chip", False)),
            with_tattoo=bool(data.get("with_tattoo", False)),
            without_identification=bool(data.get("without_identification", False)),
            only_without_coordinates=bool(data.get("only_without_coordinates", False)),
            transponder=str(data.get("transponder", "")),
            max_age_days=age or None,
        )
        return cls(
            filters,
            interval,
            max_pages,
            bool(data.get("persistent_notifications", False)),
            target,
            bool(data.get("notify_initial", False)),
        )
