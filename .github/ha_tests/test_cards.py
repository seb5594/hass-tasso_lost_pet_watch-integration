"""Exercise the dashboard data boundary and configurable notification delivery."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from aiotasso_tierregister import TassoConnectionError

from custom_components.tasso_tierregister.cards import websocket_detail, websocket_reports
from custom_components.tasso_tierregister.domain.profile import SearchProfile
from custom_components.tasso_tierregister.infrastructure.notifications import (
    notify,
    render_action_data,
)

DOMAIN = "tasso_tierregister"


async def test_card_reports_and_selected_detail(hass, client):
    report = client.get_report.return_value
    hass.data[DOMAIN] = {
        "area": SimpleNamespace(
            data=SimpleNamespace(reports=(report,)), monitor=SimpleNamespace(gateway=client)
        )
    }
    connection = Mock()
    websocket_reports(hass, connection, {"id": 1})
    listing = connection.send_result.call_args.args[1]
    assert listing[0]["snr"] == report.snr
    assert listing[0]["reporting_links"]["hotline"].startswith("tel:")

    await websocket_detail(hass, connection, {"id": 2, "snr": report.snr})
    detail = connection.send_result.call_args.args[1]
    assert detail["snr"] == report.snr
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
    connection.send_error.assert_called_with(4, "unavailable", "TASSO details are unavailable")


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
    assert calls[-1][2]["variables"]["title"].startswith("TASSO:")
    assert "TASSO hotline" in calls[-1][2]["variables"]["message"]
