"""Serve the dashboard card and authenticated pet profiles."""

import asyncio
import importlib
import inspect
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components import frontend, websocket_api
from homeassistant.core import callback
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from lost_pet_watch_api import TassoError, get_reporting_links

from .const import DOMAIN, LEGACY_DOMAIN

CARD_PATH = "/lost-pet-watch-card.js"
LEGACY_CARD_PATH = "/tasso-tierregister-card.js"
_LOGGER = logging.getLogger(__name__)


def _card_report(report, coordinator):
    """Add the search center needed to describe a notice's direction."""
    item = report.to_dict()
    entry = getattr(coordinator, "entry", None)
    latitude = entry.data.get("latitude") if entry is not None else None
    longitude = entry.data.get("longitude") if entry is not None else None
    if latitude is not None and longitude is not None:
        item["search_center"] = {
            "latitude": latitude,
            "longitude": longitude,
            "name": getattr(entry, "title", ""),
        }
    item["reporting_links"] = get_reporting_links(report.snr)
    return item


async def async_register_card(hass):
    """Serve the card and load its module automatically in the HA frontend."""
    lock = hass.data.setdefault(f"{DOMAIN}_card_lock", asyncio.Lock())
    async with lock:
        if not hass.data.get(f"{DOMAIN}_card_registered"):
            if hass.http is None and not await async_setup_component(hass, "http", {}):
                _LOGGER.warning("Could not register the TASSO e.V. card: HTTP is unavailable")
                return
            path = str(Path(__file__).parent / "www" / "lost-pet-watch-card.js")
            # An already loaded old integration owns this URL in the current HA session.
            # Its file remains available until the next restart, so don't register it twice.
            static_paths = [CARD_PATH]
            if not hass.data.get(f"{LEGACY_DOMAIN}_card_registered"):
                static_paths.append(LEGACY_CARD_PATH)
            if hasattr(hass.http, "async_register_static_paths"):
                static_path_config = importlib.import_module(
                    "homeassistant.components.http"
                ).StaticPathConfig
                result = hass.http.async_register_static_paths(
                    [static_path_config(url, path, True) for url in static_paths]
                )
                if inspect.isawaitable(result):
                    await result
            else:
                for url in static_paths:
                    hass.http.register_static_path(url, path, cache_headers=True)
            websocket_api.async_register_command(hass, websocket_reports)
            websocket_api.async_register_command(hass, websocket_legacy_reports)
            websocket_api.async_register_command(hass, websocket_detail)
            websocket_api.async_register_command(hass, websocket_legacy_detail)
            hass.data[f"{DOMAIN}_card_registered"] = True

        if hass.data.get(f"{DOMAIN}_card_frontend_registered"):
            return
        if frontend.DATA_EXTRA_MODULE_URL not in hass.data:
            await async_setup_component(hass, "frontend", {})
            if frontend.DATA_EXTRA_MODULE_URL not in hass.data:
                _LOGGER.warning(
                    "Could not load the TASSO e.V. card automatically: frontend is unavailable"
                )
                return
        integration = await async_get_integration(hass, DOMAIN)
        frontend.add_extra_js_url(hass, f"{CARD_PATH}?v={integration.manifest['version']}")
        hass.data[f"{DOMAIN}_card_frontend_registered"] = True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/reports"})
@callback
def websocket_reports(hass, connection, msg):
    """Return current full public reports from all configured search areas."""
    reports: dict[str, dict[str, Any]] = {}
    for coordinator in hass.data.get(DOMAIN, {}).values():
        if coordinator.data is None:
            continue
        for report in coordinator.data.reports:
            item = _card_report(report, coordinator)
            current = reports.get(report.snr)
            distance, current_distance = item.get("distance_km"), (current or {}).get("distance_km")
            if (
                current is None
                or current_distance is None
                or (distance is not None and distance < current_distance)
            ):
                reports[report.snr] = item
    connection.send_result(msg["id"], list(reports.values()))


@websocket_api.websocket_command({vol.Required("type"): f"{LEGACY_DOMAIN}/reports"})
@callback
def websocket_legacy_reports(hass, connection, msg):
    """Keep old cards working after their search areas move to the new domain."""
    websocket_reports(hass, connection, msg)


async def _async_send_detail(hass, connection, msg) -> None:
    """Enrich one selected public notice without bloating sensor attributes."""
    for coordinator in hass.data.get(DOMAIN, {}).values():
        if coordinator.data is None:
            continue
        report = next((item for item in coordinator.data.reports if item.snr == msg["snr"]), None)
        if report is None:
            continue
        try:
            detail = await coordinator.monitor.gateway.get_report(report.snr)
        except TassoError:
            connection.send_error(msg["id"], "unavailable", "TASSO e.V. details are unavailable")
            return
        detail = replace(
            detail,
            latitude=report.latitude,
            longitude=report.longitude,
            distance_km=report.distance_km,
        )
        item = _card_report(detail, coordinator)
        connection.send_result(msg["id"], item)
        return
    connection.send_error(msg["id"], "not_found", "Notice not found")


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/detail",
        vol.Required("snr"): str,
    }
)
@websocket_api.async_response
async def websocket_detail(hass, connection, msg):
    """Serve detail requests for the current card protocol."""
    await _async_send_detail(hass, connection, msg)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{LEGACY_DOMAIN}/detail",
        vol.Required("snr"): str,
    }
)
@websocket_api.async_response
async def websocket_legacy_detail(hass, connection, msg):
    """Keep legacy detail links connected to the migrated public notice data."""
    await _async_send_detail(hass, connection, msg)
