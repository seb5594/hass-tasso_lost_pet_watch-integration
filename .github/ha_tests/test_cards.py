"""Exercise the dashboard data boundary and configurable notification delivery."""

import asyncio
import inspect
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.components import frontend
from homeassistant.setup import async_setup_component
from lost_pet_watch_api import TassoConnectionError

from custom_components.lost_pet_watch import cards
from custom_components.lost_pet_watch.cards import websocket_detail, websocket_reports
from custom_components.lost_pet_watch.domain.profile import SearchProfile
from custom_components.lost_pet_watch.infrastructure.notifications import (
    notify,
    render_action_data,
)

DOMAIN = "lost_pet_watch"


async def _invoke_websocket(handler, hass, connection, message):
    """Handle both the async websocket decorator and its legacy sync wrapper."""
    result = handler(hass, connection, message)
    if inspect.isawaitable(result):
        await result
    else:
        await hass.async_block_till_done()


async def test_card_module_is_loaded_once_even_for_parallel_search_areas(monkeypatch):
    """One card script and one set of socket commands serve every configured area."""
    http = SimpleNamespace(register_static_path=Mock())
    hass = SimpleNamespace(data={frontend.DATA_EXTRA_MODULE_URL: set()}, http=http)
    register_command = Mock()
    get_integration = AsyncMock(return_value=SimpleNamespace(manifest={"version": "2026.12.06.3"}))
    monkeypatch.setattr(cards.websocket_api, "async_register_command", register_command)
    monkeypatch.setattr(cards, "async_get_integration", get_integration)

    await asyncio.gather(cards.async_register_card(hass), cards.async_register_card(hass))

    assert [call.args[0] for call in http.register_static_path.call_args_list] == [
        "/lost-pet-watch-card.js",
        "/tasso-tierregister-card.js",
    ]
    assert register_command.call_count == 4
    assert {call.args[1]._ws_command for call in register_command.call_args_list} == {
        "lost_pet_watch/reports",
        "lost_pet_watch/detail",
        "tasso_tierregister/reports",
        "tasso_tierregister/detail",
    }
    assert hass.data[frontend.DATA_EXTRA_MODULE_URL] == {"/lost-pet-watch-card.js?v=2026.12.06.3"}
    get_integration.assert_awaited_once()


async def test_card_can_register_static_paths_asynchronously(monkeypatch):
    """Newer HA static path APIs get both current and compatibility URLs."""
    static_paths = AsyncMock()
    hass = SimpleNamespace(
        data={frontend.DATA_EXTRA_MODULE_URL: set()},
        http=SimpleNamespace(async_register_static_paths=static_paths),
    )
    register_command = Mock()
    monkeypatch.setattr(cards.websocket_api, "async_register_command", register_command)
    monkeypatch.setattr(
        cards.importlib,
        "import_module",
        lambda _: SimpleNamespace(StaticPathConfig=lambda url, path, cache: (url, path, cache)),
    )
    monkeypatch.setattr(
        cards,
        "async_get_integration",
        AsyncMock(return_value=SimpleNamespace(manifest={"version": "2026.12.06.3"})),
    )

    await cards.async_register_card(hass)

    registered = static_paths.await_args.args[0]
    assert [item[0] for item in registered] == [
        "/lost-pet-watch-card.js",
        "/tasso-tierregister-card.js",
    ]


async def test_card_setup_handles_missing_http_component(monkeypatch):
    """A missing HTTP service skips registration without blocking integration setup."""
    hass = SimpleNamespace(data={}, http=None)
    setup_http = AsyncMock(return_value=False)
    monkeypatch.setattr(cards, "async_setup_component", setup_http)

    await cards.async_register_card(hass)

    setup_http.assert_awaited_once_with(hass, "http", {})
    assert not hass.data.get(f"{DOMAIN}_card_registered")


async def test_card_registration_preserves_existing_legacy_static_route(monkeypatch):
    """An active old component keeps its registered URL until Home Assistant restarts."""
    http = SimpleNamespace(register_static_path=Mock())
    hass = SimpleNamespace(
        data={
            frontend.DATA_EXTRA_MODULE_URL: set(),
            "tasso_tierregister_card_registered": True,
        },
        http=http,
    )
    register_command = Mock()
    monkeypatch.setattr(cards.websocket_api, "async_register_command", register_command)
    monkeypatch.setattr(
        cards,
        "async_get_integration",
        AsyncMock(return_value=SimpleNamespace(manifest={"version": "2026.12.06.3"})),
    )

    await cards.async_register_card(hass)

    http.register_static_path.assert_called_once()
    assert http.register_static_path.call_args.args[0] == "/lost-pet-watch-card.js"
    assert register_command.call_count == 4


async def test_card_is_available_without_a_manual_lovelace_resource(hass, monkeypatch):
    """HA's module registry receives the card without a Lovelace resource entry."""
    assert await async_setup_component(hass, "http", {})
    # The minimal runtime matrix omits hass_frontend's static files.
    hass.data[frontend.DATA_EXTRA_MODULE_URL] = set()
    get_integration = AsyncMock(return_value=SimpleNamespace(manifest={"version": "2026.12.04.1"}))
    monkeypatch.setattr(cards, "async_get_integration", get_integration)

    await cards.async_register_card(hass)

    assert "/lost-pet-watch-card.js?v=2026.12.04.1" in hass.data[frontend.DATA_EXTRA_MODULE_URL]


async def test_card_reports_and_selected_detail(hass, client):
    image_urls = (
        "https://www.tasso.net/photo-one.png",
        "https://www.tasso.net/photo-two.png",
    )
    report = replace(client.get_report.return_value, distance_km=1.2, image_urls=image_urls)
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

    await _invoke_websocket(websocket_detail, hass, connection, {"id": 2, "snr": report.snr})
    detail = connection.send_result.call_args.args[1]
    assert detail["snr"] == report.snr
    assert detail["image_urls"] == list(image_urls)
    assert detail["primary_image_url"] == image_urls[0]
    assert detail["search_center"]["name"] == "Home"
    client.get_report.assert_awaited_once_with(report.snr)
    await _invoke_websocket(websocket_detail, hass, connection, {"id": 3, "snr": "missing"})
    connection.send_error.assert_called_with(3, "not_found", "Notice not found")


async def test_legacy_card_websocket_commands_use_new_data_and_nearest_duplicate(hass, client):
    from custom_components.lost_pet_watch.cards import (
        websocket_legacy_detail,
        websocket_legacy_reports,
    )

    report = client.get_report.return_value
    farther = replace(report, distance_km=8.2)
    nearer = replace(report, distance_km=1.4)
    hass.data[DOMAIN] = {
        "empty": SimpleNamespace(data=None),
        "far": SimpleNamespace(data=SimpleNamespace(reports=(farther,)), entry=None),
        "near": SimpleNamespace(data=SimpleNamespace(reports=(nearer,)), entry=None),
    }
    connection = Mock()

    websocket_legacy_reports(hass, connection, {"id": 5})

    rows = connection.send_result.call_args.args[1]
    assert len(rows) == 1
    assert rows[0]["distance_km"] == 1.4
    assert "search_center" not in rows[0]
    await _invoke_websocket(websocket_legacy_detail, hass, connection, {"id": 6, "snr": "missing"})
    connection.send_error.assert_called_with(6, "not_found", "Notice not found")


async def test_card_detail_handles_provider_failure(hass, client):
    report = client.get_report.return_value
    hass.data[DOMAIN] = {
        "area": SimpleNamespace(
            data=SimpleNamespace(reports=(report,)), monitor=SimpleNamespace(gateway=client)
        )
    }
    client.get_report.side_effect = TassoConnectionError("offline")
    connection = Mock()
    await _invoke_websocket(websocket_detail, hass, connection, {"id": 4, "snr": report.snr})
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
    assert calls[-1][2]["variables"]["title"].startswith("TASSO Lost Pet Watch:")
    assert "TASSO e.V. hotline" in calls[-1][2]["variables"]["message"]
