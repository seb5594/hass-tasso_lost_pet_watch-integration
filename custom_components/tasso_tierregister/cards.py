"""Serve the dashboard card and authenticated pet profiles."""

import asyncio
import importlib
import logging
from dataclasses import replace
from pathlib import Path

import voluptuous as vol
from aiotasso_tierregister import TassoError, get_reporting_links
from homeassistant.components import frontend, websocket_api
from homeassistant.core import callback
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component

from .const import DOMAIN

CARD_PATH = "/tasso-tierregister-card.js"
_LOGGER = logging.getLogger(__name__)


async def async_register_card(hass):
    """Serve the card and load its module automatically in the HA frontend."""
    lock = hass.data.setdefault(f"{DOMAIN}_card_lock", asyncio.Lock())
    async with lock:
        if not hass.data.get(f"{DOMAIN}_card_registered"):
            if hass.http is None and not await async_setup_component(hass, "http", {}):
                _LOGGER.warning("Could not register the TASSO card: HTTP is unavailable")
                return
            path = str(Path(__file__).parent / "www" / "tasso-tierregister-card.js")
            if hasattr(hass.http, "async_register_static_paths"):
                static_path_config = importlib.import_module(
                    "homeassistant.components.http"
                ).StaticPathConfig
                await hass.http.async_register_static_paths(
                    [static_path_config(CARD_PATH, path, True)]
                )
            else:
                hass.http.register_static_path(CARD_PATH, path, cache_headers=True)
            websocket_api.async_register_command(hass, websocket_reports)
            websocket_api.async_register_command(hass, websocket_detail)
            hass.data[f"{DOMAIN}_card_registered"] = True

        if hass.data.get(f"{DOMAIN}_card_frontend_registered"):
            return
        if frontend.DATA_EXTRA_MODULE_URL not in hass.data:
            await async_setup_component(hass, "frontend", {})
            if frontend.DATA_EXTRA_MODULE_URL not in hass.data:
                _LOGGER.warning(
                    "Could not load the TASSO card automatically: frontend is unavailable"
                )
                return
        integration = await async_get_integration(hass, DOMAIN)
        frontend.add_extra_js_url(hass, f"{CARD_PATH}?v={integration.manifest['version']}")
        hass.data[f"{DOMAIN}_card_frontend_registered"] = True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/reports"})
@callback
def websocket_reports(hass, connection, msg):
    """Return current full public reports from all configured search areas."""
    reports = {}
    for coordinator in hass.data.get(DOMAIN, {}).values():
        if coordinator.data is None:
            continue
        for report in coordinator.data.reports:
            item = report.to_dict()
            item["reporting_links"] = get_reporting_links(report.snr)
            reports[report.snr] = item
    connection.send_result(msg["id"], list(reports.values()))


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/detail", vol.Required("snr"): str}
)
async def websocket_detail(hass, connection, msg):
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
            connection.send_error(msg["id"], "unavailable", "TASSO details are unavailable")
            return
        detail = replace(
            detail,
            latitude=report.latitude,
            longitude=report.longitude,
            distance_km=report.distance_km,
        )
        connection.send_result(
            msg["id"], {**detail.to_dict(), "reporting_links": get_reporting_links(report.snr)}
        )
        return
    connection.send_error(msg["id"], "not_found", "Notice not found")
