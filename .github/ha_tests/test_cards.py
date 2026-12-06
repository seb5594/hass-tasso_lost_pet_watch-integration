"""Exercise the dashboard data boundary and configurable notification delivery."""

import asyncio
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from aiotasso_tierregister import TassoConnectionError
from homeassistant.components import frontend
from homeassistant.setup import async_setup_component

from custom_components.tasso_tierregister import cards
from custom_components.tasso_tierregister.cards import websocket_detail, websocket_reports
from custom_components.tasso_tierregister.domain.profile import SearchProfile
from custom_components.tasso_tierregister.infrastructure.notifications import (
    notify,
    render_action_data,
)

DOMAIN = "tasso_tierregister"


async def test_card_module_is_loaded_once_even_for_parallel_search_areas(monkeypatch):
    """One card script and one set of socket commands serve every configured area."""
    http = SimpleNamespace(register_static_path=Mock())
    hass = SimpleNamespace(data={frontend.DATA_EXTRA_MODULE_URL: set()}, http=http)
    register_command = Mock()
    get_integration = AsyncMock(return_value=SimpleNamespace(manifest={"version": "2026.12.04.1"}))
    monkeypatch.setattr(cards.websocket_api, "async_register_command", register_command)
    monkeypatch.setattr(cards, "async_get_integration", get_integration)

    await asyncio.gather(cards.async_register_card(hass), cards.async_register_card(hass))

    http.register_static_path.assert_called_once()
    assert register_command.call_count == 2
    assert hass.data[frontend.DATA_EXTRA_MODULE_URL] == {
        "/tasso-tierregister-card.js?v=2026.12.04.1"
    }
    get_integration.assert_awaited_once()


async def test_card_is_available_without_a_manual_lovelace_resource(hass, monkeypatch):
    """HA's module registry receives the card without a Lovelace resource entry."""
    assert await async_setup_component(hass, "http", {})
    # The minimal runtime matrix omits hass_frontend's static files.
    hass.data[frontend.DATA_EXTRA_MODULE_URL] = set()
    get_integration = AsyncMock(return_value=SimpleNamespace(manifest={"version": "2026.12.04.1"}))
    monkeypatch.setattr(cards, "async_get_integration", get_integration)

    await cards.async_register_card(hass)

    assert "/tasso-tierregister-card.js?v=2026.12.04.1" in hass.data[frontend.DATA_EXTRA_MODULE_URL]


async def test_card_reports_and_selected_detail(hass, client):
    image_urls = (
        "https://www.tasso.net/photo-one.png",
        "https://www.tasso.net/photo-two.png",
    )
    report = replace(
        client.get_report.return_value, distance_km=1.2, image_urls=image_urls
    )
    client.get_report.return_value = report
    hass.data[DOMAIN] = {
        "area": SimpleNamespace(
            entry=SimpleNamespace(data={"latitude": 50.1, "longitude": 8.7}, title="Home"),
            data=SimpleNamespace(reports=(report,)),
            monitor=SimpleNamespace(gateway=client),
        )
    }
    connection = Mock()
    websocket_reports(hass, connection, {"id": 1})
    listing = connection.send_result.call_args.args[1]
    assert listing[0]["snr"] == report.snr
    assert listing[0]["reporting_links"]["hotline"].startswith("tel:")
    assert listing[0]["distance_km"] == 1.2
    assert listing[0]["image_urls"] == list(image_urls)
    assert listing[0]["search_center"] == {
        "latitude": 50.1,
        "longitude": 8.7,
        "name": "Home",
    }

    await websocket_detail(hass, connection, {"id": 2, "snr": report.snr})
    detail = connection.send_result.call_args.args[1]
    assert detail["snr"] == report.snr
    assert detail["image_urls"] == list(image_urls)
    assert detail["primary_image_url"] == image_urls[0]
    assert detail["search_center"]["name"] == "Home"
    client.get_report.assert_awaited_once_with(report.snr)
    await websocket_detail(hass, connection, {"id": 3, "snr": "missing"})
    connection.send_error.assert_called_with(3, "not_found", "Notice not found")


async def test_card_detail_handles_provider_failure(hass, client):
    report = client.get_report.return_value
    hass.data[DOMAIN] = {
        "area": SimpleNamespace(
            data=SimpleNamespace(reports=(report,)), monitor=SimpleNamespace(gateway=client)
        )
    }
    client.get_report.side_effect = TassoConnectionError("offline")
    connection = Mock()
    await websocket_detail(hass, connection, {"id": 4, "snr": report.snr})
    connection.send_error.assert_called_with(4, "unavailable", "TASSO e.V. details are unavailable")


@pytest.mark.parametrize(
    "value",
    ["not-json", "{}", '[{"action": "bad"}]', '[{"action": "light.turn_on", "data": []}]'],
)
def test_invalid_notification_actions_are_rejected(value):
    with pytest.raises(ValueError):
        SearchProfile.from_mapping(
            {"latitude": 50.1, "longitude": 8.7, "notification_actions": value}
        )


def test_action_variables_replace_nested_strings():
    assert render_action_data(
        {"variables": ["{{ title }}", {"text": "{{ message }}"}, 2]}, "Missing pet", "Near home"
    ) == {"variables": ["Missing pet", {"text": "Near home"}, 2]}


async def test_multiple_notify_services_and_script_action(hass, client):
    profile = SearchProfile.from_mapping(
        {
            "latitude": 50.1,
            "longitude": 8.7,
            "notify_services": "notify.phone, notify.tablet",
            "notification_actions": (
                '[{"action":"script.turn_on","data":'
                '{"entity_id":"script.pet_alert","variables":'
                '{"title":"{{ title }}","message":"{{ message }}"}}}]'
            ),
        }
    )
    calls = []

    async def record(call):
        calls.append((call.domain, call.service, call.data))

    hass.services.async_register("persistent_notification", "create", record)
    hass.services.async_register("notify", "phone", record)
    hass.services.async_register("notify", "tablet", record)
    hass.services.async_register("script", "turn_on", record)
    await notify(hass, "area", profile, client.get_report.return_value)
    assert [item[:2] for item in calls] == [
        ("persistent_notification", "create"),
        ("notify", "phone"),
        ("notify", "tablet"),
        ("script", "turn_on"),
    ]
    assert calls[-1][2]["variables"]["title"].startswith("TASSO e.V.:")
    assert "TASSO e.V. hotline" in calls[-1][2]["variables"]["message"]
