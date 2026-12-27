"""Exercise user-facing HTTP forms and reject service inputs before network access."""

import json
from unittest.mock import AsyncMock

import pytest
import voluptuous as vol
from homeassistant.components import frontend
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component

from custom_components.lost_pet_watch.domain.profile import SearchProfile
from custom_components.lost_pet_watch.services import async_register_services

DOMAIN = "lost_pet_watch"


async def test_frontend_flow_is_json_serializable(hass, hass_client, client, monkeypatch):
    from custom_components.lost_pet_watch import config_flow
    from custom_components.lost_pet_watch.cards import async_register_card

    # Exercise the real HTTP flow and entry setup without any external DNS/HTTP.
    monkeypatch.setattr(config_flow, "async_address_label", AsyncMock(return_value=""))
    monkeypatch.setattr(config_flow, "async_place_label", AsyncMock(return_value=""))
    # Like the card tests, model the minimal fixture's frontend registration state.
    hass.data[frontend.DATA_EXTRA_MODULE_URL] = set()
    assert await async_setup_component(hass, "config", {})
    # Older aiohttp test servers freeze the static router as soon as the client starts.
    await async_register_card(hass)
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
    await hass.async_block_till_done()
    client.search_missing_pets.assert_awaited_once()
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_unload(entry.entry_id)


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
    from custom_components.lost_pet_watch.infrastructure import geocoding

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
    from custom_components.lost_pet_watch.infrastructure import geocoding

    class Session:
        def get(self, *args, **kwargs):
            raise RuntimeError("network resolver unavailable")

    monkeypatch.setattr(geocoding, "async_get_clientsession", lambda _: Session())
    assert await geocoding.async_place_label(hass, 50.1, 8.7) == ""


async def test_geocoding_without_postcode_or_locality_returns_empty(hass, monkeypatch):
    from custom_components.lost_pet_watch.infrastructure import geocoding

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
    from custom_components.lost_pet_watch.infrastructure import geocoding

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
    from custom_components.lost_pet_watch.infrastructure import geocoding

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
    cache = hass.data["lost_pet_watch_geocoding"]
    cache["cache"][(50.1, 8.7)] = ({}, 0)
    cache["next_at"] = 0
    assert await geocoding.async_place_label(hass, 50.1, 8.7) == "63067 Offenbach"
    assert session.calls == 2


def test_setup_schema_falls_back_to_first_available_zone_and_exposes_lookup():
    from custom_components.lost_pet_watch.config_flow import schema, setup_schema

    fallback = setup_schema(
        {"zone_entity_id": "zone.deleted", "radius_km": 25}, {"zone.work": "Office"}
    )
    fields = {marker.schema: marker for marker in fallback.schema}
    assert fields["zone_entity_id"].default() == "zone.work"
    assert fields["radius_km"].default() == 25
    extended = schema({}, offer_lookup=True)
    assert "lookup_place" in {marker.schema for marker in extended.schema}


@pytest.mark.parametrize(
    "values,expected",
    [
        ({"latitude": "bad", "longitude": 0}, {"latitude": "invalid_coordinates"}),
        ({"latitude": 0, "longitude": 181}, {"longitude": "invalid_coordinates"}),
        ({"latitude": 0, "longitude": 0, "radius_km": 13}, {"radius_km": "invalid_radius"}),
        (
            {"latitude": 0, "longitude": 0, "transponder": "123"},
            {"transponder": "invalid_transponder"},
        ),
        (
            {"latitude": 0, "longitude": 0, "notify_service": "notify.Bad"},
            {"notify_service": "invalid_notify"},
        ),
    ],
)
def test_field_errors_name_the_rejected_setup_values(values, expected):
    from custom_components.lost_pet_watch.config_flow import field_errors

    assert field_errors(values) == expected


async def test_zone_address_lookup_handles_zone_removed_during_form_load(hass, monkeypatch):
    from custom_components.lost_pet_watch import config_flow

    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    monkeypatch.setattr(config_flow, "zone_options", lambda _: {"zone.work": "Office"})
    monkeypatch.setattr(type(hass.states), "get", lambda _states, _entity_id: None)

    assert await config_flow.async_zone_options(hass) == {"zone.work": "Office"}


async def test_zone_address_lookup_skips_malformed_and_non_finite_coordinates(hass, monkeypatch):
    from types import SimpleNamespace

    from custom_components.lost_pet_watch import config_flow

    monkeypatch.setattr(
        config_flow,
        "zone_options",
        lambda _: {"zone.bad": "Bad", "zone.nan": "NaN"},
    )
    states = {
        "zone.bad": SimpleNamespace(
            name="Bad", entity_id="zone.bad", attributes={"latitude": "oops", "longitude": 1}
        ),
        "zone.nan": SimpleNamespace(
            name="NaN", entity_id="zone.nan", attributes={"latitude": "nan", "longitude": 1}
        ),
    }
    monkeypatch.setattr(type(hass.states), "get", lambda _states, entity_id: states.get(entity_id))
    lookup = AsyncMock()
    monkeypatch.setattr(config_flow, "async_address_label", lookup)

    assert await config_flow.async_zone_options(hass) == {
        "zone.bad": "Bad",
        "zone.nan": "NaN",
    }
    lookup.assert_not_awaited()
