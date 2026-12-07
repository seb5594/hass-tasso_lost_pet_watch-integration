"""Deliver optional notifications without coupling them to data availability."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from lost_pet_watch_api import MissingPetReport, get_reporting_links

from ..const import EVENT_NEW_REPORT, INTEGRATION_NAME, LEGACY_DOMAIN, LEGACY_EVENT_NEW_REPORT
from ..domain.profile import SearchProfile

_LOGGER = logging.getLogger(__name__)


def render_action_data(value: Any, title: str, message: str) -> Any:
    """Replace the two documented action variables in nested service data."""
    if isinstance(value, str):
        return value.replace("{{ title }}", title).replace("{{ message }}", message)
    if isinstance(value, list):
        return [render_action_data(item, title, message) for item in value]
    if isinstance(value, dict):
        return {key: render_action_data(item, title, message) for key, item in value.items()}
    return value


async def notify(
    hass: HomeAssistant, entry_id: str, profile: SearchProfile, report: MissingPetReport
) -> None:
    links = get_reporting_links(report.snr)
    payload = {"entry_id": entry_id, **report.to_dict(), "reporting_links": links}
    hass.bus.async_fire(EVENT_NEW_REPORT, payload)
    hass.bus.async_fire(LEGACY_EVENT_NEW_REPORT, payload)
    title = f"{INTEGRATION_NAME}: {report.name} ({report.snr})"
    lines = [
        f"{key}: {value}"
        for key, value in (
            ("Species", report.species),
            ("Breed", report.breed),
            ("Sex", report.sex),
            ("Color", report.color),
            ("Birth date/year", report.birth_date_text),
            ("Identification hint", report.marking_hint),
            ("Lost", report.loss_date),
            ("Location", report.loss_location),
            (
                "Distance (km)",
                round(report.distance_km, 1) if report.distance_km is not None else None,
            ),
            ("Markings", report.special_features),
            ("Notes", report.description),
            ("Poster", report.poster_url),
            ("TASSO e.V. hotline", links["hotline"]),
        )
        if value is not None
    ]
    message = "\n".join([*lines, report.detail_url])
    # Keep persistent notification IDs stable across the domain migration.
    identifier = f"{LEGACY_DOMAIN}_{entry_id}_{report.snr}"
    calls: list[tuple[str, str, dict[str, Any]]] = []
    if (
        profile.persistent_notifications
        or profile.notify_service
        or profile.notify_services
        or profile.notification_actions
    ):
        calls.append(
            (
                "persistent_notification",
                "create",
                {
                    "title": title,
                    "message": message
                    + (f"\n![Pet]({report.primary_image_url})" if report.primary_image_url else ""),
                    "notification_id": identifier,
                },
            )
        )
    for target in dict.fromkeys((profile.notify_service, *profile.notify_services)):
        if not target:
            continue
        domain, service = target.split(".", 1)
        calls.append(
            (
                domain,
                service,
                {
                    "title": title,
                    "message": message,
                    "data": {
                        "url": report.detail_url,
                        "clickAction": report.detail_url,
                        "tag": identifier,
                        **({"image": report.primary_image_url} if report.primary_image_url else {}),
                    },
                },
            )
        )
    for action in profile.notification_actions:
        action_name = action.get("action") or action["service"]
        domain, service = action_name.split(".", 1)
        data = {**action.get("target", {}), **action.get("data", {})}
        calls.append((domain, service, render_action_data(data, title, message)))
    for domain, service, data in calls:
        try:
            await hass.services.async_call(domain, service, data, blocking=True)
        except (HomeAssistantError, ValueError):
            _LOGGER.warning(
                "Could not deliver a TASSO Lost Pet Watch notification via %s.%s", domain, service
            )
