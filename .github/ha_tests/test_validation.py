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
    assert fields["zone_entity_id"]["default"] == "__home__"
    assert fields["radius_km"]["default"] == 20
    assert len(fields) == 2
    json.dumps(form, allow_nan=False)
    response = await http.post(
        f"/api/config/config_entries/flow/{form['flow_id']}",
        json={"zone_entity_id": "__home__", "radius_km": 20},
    )
    assert response.status == 200, await response.text()
    result = await response.json()
    assert result["type"] == "create_entry"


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


async def test_geocoding_returns_postcode_and_zone_address(hass, monkeypatch):
    from custom_components.tasso_tierregister.infrastructure import geocoding

    class Response:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        def raise_for_status(self):
            return None

        async def json(self):
            return {
                "address": {
                    "postcode": "63067",
                    "city": "Offenbach am Main",
                    "road": "Main Street",
                    "house_number": "1",
                }
            }

    class Session:
        calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            return Response()

    session = Session()
    monkeypatch.setattr(geocoding, "async_get_clientsession", lambda _: session)
    assert (
        await geocoding.async_address_label(hass, 50.1061, 8.7487)
        == "Main Street 1, 63067 Offenbach am Main"
    )
    assert await geocoding.async_place_label(hass, 50.1061, 8.7487) == "63067 Offenbach am Main"
    assert session.calls == 1


async def test_geocoding_provider_failure_does_not_block_setup(hass, monkeypatch):
    from custom_components.tasso_tierregister.infrastructure import geocoding

    class Session:
        def get(self, *args, **kwargs):
            raise RuntimeError("network resolver unavailable")

    monkeypatch.setattr(geocoding, "async_get_clientsession", lambda _: Session())
    assert await geocoding.async_place_label(hass, 50.1, 8.7) == ""


async def test_geocoding_without_postcode_or_locality_returns_empty(hass, monkeypatch):
    from custom_components.tasso_tierregister.infrastructure import geocoding

    class Response:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        def raise_for_status(self):
            return None

        async def json(self):
            return {"address": {}}

    class Session:
        def get(self, *args, **kwargs):
            return Response()

    monkeypatch.setattr(geocoding, "async_get_clientsession", lambda _: Session())
    assert await geocoding.async_place_label(hass, 50.1, 8.7) == ""


async def test_geocoding_ignores_malformed_provider_data(hass, monkeypatch):
    from custom_components.tasso_tierregister.infrastructure import geocoding

    class Response:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        def raise_for_status(self):
            return None

        async def json(self):
            return ["not an address"]

    class Session:
        def get(self, *args, **kwargs):
            return Response()

    monkeypatch.setattr(geocoding, "async_get_clientsession", lambda _: Session())
    assert await geocoding.async_address_label(hass, 50.1, 8.7) == ""


async def test_failed_address_lookup_can_retry_after_its_cache_expires(hass, monkeypatch):
    from custom_components.tasso_tierregister.infrastructure import geocoding

    class Response:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        def raise_for_status(self):
            return None

        async def json(self):
            return {"address": {"postcode": "63067", "city": "Offenbach"}}

    class Session:
        calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("temporary outage")
            return Response()

    session = Session()
    monkeypatch.setattr(geocoding, "async_get_clientsession", lambda _: session)
    assert await geocoding.async_place_label(hass, 50.1, 8.7) == ""
    cache = hass.data["tasso_tierregister_geocoding"]
    cache["cache"][(50.1, 8.7)] = ({}, 0)
    cache["next_at"] = 0
    assert await geocoding.async_place_label(hass, 50.1, 8.7) == "63067 Offenbach"
    assert session.calls == 2
