"""Validate configuration identically during setup and later option changes."""

from __future__ import annotations

import hashlib
import json
import math
import re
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
    notify_services: tuple[str, ...] = ()
    notification_actions: tuple[dict[str, Any], ...] = ()

    @property
    def fingerprint(self) -> str:
        """Only query changes establish a new baseline; notification edits do not."""
        return hashlib.sha256(json.dumps(asdict(self.filters), sort_keys=True).encode()).hexdigest()

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> SearchProfile:
        for key in (
            "latitude",
            "longitude",
            "radius_km",
            "country",
            "max_age_days",
            "interval_hours",
            "max_pages",
        ):
            if key not in data:
                continue
            value = data[key]
            if isinstance(value, bool) or not isinstance(value, (int, float, str)):
                raise TassoValidationError(f"Invalid number for {key}")
            try:
                number = float(value)
            except (ValueError, OverflowError) as error:
                raise TassoValidationError(f"Invalid number for {key}") from error
            if not math.isfinite(number) or (
                key not in ("latitude", "longitude") and not number.is_integer()
            ):
                raise TassoValidationError(f"Invalid number for {key}")
        for key in (
            "require_image",
            "require_location",
            "include_without_coordinates",
            "with_chip",
            "with_tattoo",
            "without_identification",
            "only_without_coordinates",
            "persistent_notifications",
            "notify_initial",
        ):
            if key in data and not isinstance(data[key], bool):
                raise TassoValidationError(f"Invalid boolean for {key}")
        interval, max_pages = int(data.get("interval_hours", 6)), int(data.get("max_pages", 100))
        age = int(data.get("max_age_days", 90))
        if (
            interval < 1
            or interval > 24
            or max_pages < 1
            or max_pages > 1000
            or age < 0
            or age > 36500
        ):
            raise TassoValidationError("Invalid interval, page budget or age limit")
        target = str(data.get("notify_service", "")).strip()
        if target and not re.fullmatch(r"notify\.[a-z0-9_]+", target):
            raise TassoValidationError(
                "Select a notify service, for example notify.mobile_app_phone"
            )
        services = tuple(
            name.strip() for name in str(data.get("notify_services", "")).split(",") if name.strip()
        )
        if any(not re.fullmatch(r"notify\.[a-z0-9_]+", name) for name in services):
            raise TassoValidationError("Invalid notification service list")
        raw_actions = data.get("notification_actions", []) or []
        try:
            actions = json.loads(raw_actions) if isinstance(raw_actions, str) else raw_actions
        except ValueError as error:
            raise TassoValidationError("Notification actions must be a list") from error
        if not isinstance(actions, list) or any(
            not isinstance(action, dict)
            or not re.fullmatch(
                r"[a-z0-9_]+\.[a-z0-9_]+", str(action.get("action", action.get("service", "")))
            )
            or not isinstance(action.get("data", {}), dict)
            or not isinstance(action.get("target", {}), dict)
            for action in actions
        ):
            raise TassoValidationError("Invalid notification action")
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
            services,
            tuple(actions),
        )
