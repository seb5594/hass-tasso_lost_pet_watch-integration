"""Exercise user-facing HTTP forms and reject service inputs before network access."""

import json
from unittest.mock import AsyncMock

import pytest
import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component

from custom_components.tasso_tierregister.domain.profile import SearchProfile
from custom_components.tasso_tierregister.services import async_register_services

DOMAIN = "tasso_tierregister"


async def test_frontend_flow_is_json_serializable(hass, hass_client):
    assert await async_setup_component(hass, "config", {})
    http = await hass_client()
    response = await http.post("/api/config/config_entries/flow", json={"handler": DOMAIN})
    assert response.status == 200, await response.text()
    form = await response.json()
    assert form["type"] == "form"
    fields = {field["name"]: field for field in form["data_schema"]}
    assert fields["radius_km"]["default"] == 20
    assert fields["max_age_days"]["default"] == 90
    assert fields["require_image"]["default"] is True
    json.dumps(form, allow_nan=False)
    for invalid, status, error_key in (
        ({"latitude": "nan", "longitude": 8.7}, 200, "base"),
        ({"latitude": 50.1, "longitude": 8.7, "radius_km": 13}, 200, "base"),
        ({"latitude": 50.1, "longitude": 8.7, "max_pages": "Infinity"}, 400, "max_pages"),
        ({"latitude": 50.1, "longitude": 8.7, "notify_initial": "false"}, 400, "notify_initial"),
    ):
        response = await http.post(
            f"/api/config/config_entries/flow/{form['flow_id']}", json=invalid
        )
        assert response.status == status, await response.text()
        result = await response.json()
        if status == 400 and "errors" not in result:
            # HA 2021 returns a generic schema error instead of field errors.
            assert set(result) == {"message"}
            message = result["message"]
            assert message == "User input malformed" or (
                message.startswith("User input malformed: ") and f"data['{error_key}']" in message
            )
        else:
            assert error_key in result["errors"]
        json.dumps(result, allow_nan=False)


@pytest.mark.parametrize(
    "key,value",
    [
        ("latitude", float("nan")),
        ("longitude", float("inf")),
        ("latitude", True),
        ("radius_km", 5.5),
        ("max_pages", float("inf")),
        ("max_age_days", 36501),
        ("interval_hours", False),
        ("country", 1.5),
        ("latitude", None),
        ("notify_initial", "false"),
        ("require_image", 1),
        ("with_chip", None),
        ("notify_service", "notify.Phone"),
        ("notify_service", "notify.ä"),
        ("species", "horse"),
        ("transponder", "123"),
        ("sex", "male"),
    ],
)
def test_profile_rejects_unsafe_values(key, value):
    with pytest.raises((ValueError, TypeError)):
        SearchProfile.from_mapping({"latitude": 50.1, "longitude": 8.7, key: value})


@pytest.mark.parametrize(
    "service,data",
    [
        ("get_report", {}),
        ("get_report", {"entry_id": "loaded", "snr": "bad"}),
        ("get_report", {"entry_id": "loaded", "snr": 123}),
        ("get_report", {"entry_id": "loaded", "snr": "S1000001", "extra": True}),
        ("refresh", {"entry_id": "   "}),
        ("refresh", {"entry_id": None}),
        ("sighting_draft", {"snr": "S1000001", "location_note": "  "}),
        ("sighting_draft", {"snr": "bad", "location_note": "Park"}),
        ("validate_identifier", {"kind": "unknown", "identifier": "123"}),
        ("validate_identifier", {"kind": "tkn", "identifier": 40001}),
        ("validate_identifier", {"kind": "tkn"}),
    ],
)
async def test_invalid_services_never_reach_gateway(hass, service, data):
    coordinator = AsyncMock()
    hass.data[DOMAIN] = {"loaded": coordinator}
    async_register_services(hass)
    with pytest.raises((vol.Invalid, HomeAssistantError)):
        await hass.services.async_call(DOMAIN, service, data, blocking=True)
    coordinator.monitor.gateway.get_report.assert_not_awaited()
    coordinator.async_refresh.assert_not_awaited()


async def test_services_after_last_area_removed(hass):
    async_register_services(hass)
    hass.data.pop(DOMAIN, None)
    with pytest.raises(HomeAssistantError, match="not loaded"):
        await hass.services.async_call(DOMAIN, "refresh", {"entry_id": "removed"}, blocking=True)
