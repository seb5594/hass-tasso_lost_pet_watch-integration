"""Serve the dashboard card and authenticated pet profiles."""

import importlib
from dataclasses import replace
from pathlib import Path

import voluptuous as vol
from aiotasso_tierregister import TassoError, get_reporting_links
from homeassistant.components import websocket_api
from homeassistant.core import callback
from homeassistant.setup import async_setup_component

from .const import DOMAIN

CARD_PATH = "/tasso-tierregister-card.js"


async def async_register_card(hass):
    """Publish the card once while the first search area is loaded."""
    if hass.data.get(f"{DOMAIN}_card_registered"):
        return
    if hass.http is None and not await async_setup_component(hass, "http", {}):
        return
    path = str(Path(__file__).parent / "www" / "tasso-tierregister-card.js")
    if hasattr(hass.http, "async_register_static_paths"):
        static_path_config = importlib.import_module(
            "homeassistant.components.http"
        ).StaticPathConfig
        await hass.http.async_register_static_paths([static_path_config(CARD_PATH, path, True)])
    else:
        hass.http.register_static_path(CARD_PATH, path, cache_headers=True)
    websocket_api.async_register_command(hass, websocket_reports)
    websocket_api.async_register_command(hass, websocket_detail)
    hass.data[f"{DOMAIN}_card_registered"] = True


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
