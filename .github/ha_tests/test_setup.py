"""Boot the integration against real Home Assistant, without live website traffic."""

import asyncio
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
import voluptuous as vol
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from lost_pet_watch_api import SearchSnapshot
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "lost_pet_watch"


def get_area_device(registry, entry_id):
    identifier = (DOMAIN, entry_id)
    if hasattr(registry, "async_get_device_by_identifier"):
        return registry.async_get_device_by_identifier(identifier, entry_id)
    return registry.async_get_device({identifier})


def get_pet_device(registry, entry_id, snr):
    identifier = (DOMAIN, f"{entry_id}:{snr}")
    if hasattr(registry, "async_get_child_device_by_identifier"):
        return registry.async_get_child_device_by_identifier(identifier, entry_id)
    return registry.async_get_device({identifier})


async def test_setup_unload_and_services(hass, client):
    entry = MockConfigEntry(domain=DOMAIN, data={"latitude": 50.1, "longitude": 8.7})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert len(hass.states.async_all("sensor")) == 3
    assert len(hass.states.async_all("geo_location")) == 1
    devices = dr.async_get(hass)
    area = get_area_device(devices, entry.entry_id)
    pet = get_pet_device(devices, entry.entry_id, "S1000001")
    assert area is not None and pet is not None
    assert getattr(pet, "parent_device_id", getattr(pet, "via_device_id", None)) == area.id
    assert {item.domain for item in er.async_entries_for_device(er.async_get(hass), pet.id)} == {
        "sensor",
        "geo_location",
    }
    assert hass.services.has_service(DOMAIN, "validate_identifier")
    await hass.services.async_call(
        DOMAIN,
        "validate_identifier",
        {"identifier": "123456789012345", "kind": "transponder"},
        blocking=True,
    )
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    client.close.assert_awaited_once()


async def test_migration_setup_failure_is_reported_as_retryable(hass, monkeypatch):
    """A blocked legacy unload leaves the old entry in place for Home Assistant to retry."""
    import importlib

    from homeassistant.exceptions import ConfigEntryNotReady

    from custom_components.lost_pet_watch.const import LEGACY_DOMAIN, LEGACY_ENTRY_ID

    integration = importlib.import_module("custom_components.lost_pet_watch")
    old_entry = MockConfigEntry(domain=LEGACY_DOMAIN, data={})
    old_entry.add_to_hass(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            LEGACY_ENTRY_ID: old_entry.entry_id,
            "latitude": 50.1,
            "longitude": 8.7,
        },
    )
    prepare = AsyncMock(side_effect=RuntimeError("legacy unload failed"))
    rollback = AsyncMock()
    monkeypatch.setattr(integration, "async_prepare_migration", prepare)
    monkeypatch.setattr(integration, "async_rollback_migration", rollback)

    with pytest.raises(ConfigEntryNotReady, match="legacy unload failed"):
        await integration.async_setup_entry(hass, entry)

    prepare.assert_awaited_once_with(hass, entry)
    rollback.assert_awaited_once_with(hass, entry, old_entry, ())
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is old_entry


async def test_migration_setup_unwinds_runtime_if_service_registration_fails(hass, monkeypatch):
    """Partially created entities and the HTTP session are released on setup failure."""
    import importlib
    from types import SimpleNamespace

    from custom_components.lost_pet_watch.const import LEGACY_DOMAIN, LEGACY_ENTRY_ID
    from custom_components.lost_pet_watch.migration import LegacyMigration

    integration = importlib.import_module("custom_components.lost_pet_watch")
    old_entry = MockConfigEntry(domain=LEGACY_DOMAIN, data={})
    old_entry.add_to_hass(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            LEGACY_ENTRY_ID: old_entry.entry_id,
            "latitude": 50.1,
            "longitude": 8.7,
        },
    )
    entry.add_to_hass(hass)
    gateway = SimpleNamespace(close=AsyncMock())
    coordinator = SimpleNamespace(
        monitor=SimpleNamespace(gateway=gateway),
        async_config_entry_first_refresh=AsyncMock(),
    )
    monkeypatch.setattr(
        integration,
        "async_prepare_migration",
        AsyncMock(return_value=LegacyMigration(old_entry, ())),
    )
    monkeypatch.setattr(integration, "async_register_card", AsyncMock())
    monkeypatch.setattr(integration, "TassoClient", Mock(return_value=gateway))
    monkeypatch.setattr(integration, "TassoCoordinator", Mock(return_value=coordinator))
    monkeypatch.setattr(integration, "async_register_area_device", Mock())
    monkeypatch.setattr(integration, "forward_platforms", AsyncMock())
    monkeypatch.setattr(integration, "platforms", lambda: [])
    monkeypatch.setattr(integration, "async_register_services", Mock(side_effect=RuntimeError))
    monkeypatch.setattr(hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True))
    rollback = AsyncMock()
    monkeypatch.setattr(integration, "async_rollback_migration", rollback)

    with pytest.raises(RuntimeError):
        await integration.async_setup_entry(hass, entry)

    hass.config_entries.async_unload_platforms.assert_awaited_once_with(entry, [])
    gateway.close.assert_awaited_once()
    rollback.assert_awaited_once_with(hass, entry, old_entry, ())
    assert entry.entry_id not in hass.data.get(DOMAIN, {})


def test_pet_device_uses_native_child_registry_when_available(hass, client, monkeypatch):
    from custom_components.lost_pet_watch import devices

    parent = SimpleNamespace(id="parent-id")
    registry = SimpleNamespace(
        async_get_or_create_child=Mock(),
        async_get_device_by_identifier=Mock(return_value=parent),
    )
    monkeypatch.setattr(devices.dr, "async_get", lambda _: registry)
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id="search-entry",
        data={"latitude": 50.1, "longitude": 8.7},
    )

    info = devices.pet_device_info(hass, entry, client.get_report.return_value)

    assert info["parent_device_id"] == "parent-id"
    assert info["identifiers"] == {(DOMAIN, f"{entry.entry_id}:S1000001")}


def test_empty_native_child_device_is_removed_after_its_entities(hass, client, monkeypatch):
    from custom_components.lost_pet_watch import devices

    child = SimpleNamespace(id="child-id")
    registry = SimpleNamespace(
        async_get_child_device_by_identifier=Mock(return_value=child),
        async_remove_device=Mock(),
    )
    monkeypatch.setattr(devices.dr, "async_get", lambda _: registry)
    monkeypatch.setattr(devices.er, "async_get", lambda _: object())
    monkeypatch.setattr(devices.er, "async_entries_for_device", lambda *args: [])
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id="search-entry",
        data={"latitude": 50.1, "longitude": 8.7},
    )

    devices.async_remove_pet_device_if_empty(hass, entry, "S1000001")

    registry.async_remove_device.assert_called_once_with("child-id")


async def test_old_ha_platform_forwarding_and_runtime_data_compatibility(monkeypatch):
    from homeassistant.config_entries import ConfigEntry

    from custom_components.lost_pet_watch.infrastructure import compat

    forward = AsyncMock()
    manager = SimpleNamespace(async_forward_entry_setup=forward)
    hass = SimpleNamespace(config_entries=manager, data={DOMAIN: {}})
    entry = SimpleNamespace(entry_id="compat-entry")
    monkeypatch.setattr(compat, "platforms", lambda: ["sensor", "geo_location"])
    if not hasattr(ConfigEntry, "__annotations__"):
        monkeypatch.setattr(ConfigEntry, "__annotations__", {}, raising=False)
    monkeypatch.setitem(ConfigEntry.__annotations__, "runtime_data", object)

    await compat.forward_platforms(hass, entry)
    runtime = object()
    compat.set_runtime(hass, entry, runtime)

    assert [call.args[1] for call in forward.await_args_list] == ["sensor", "geo_location"]
    assert hass.data[DOMAIN][entry.entry_id] is runtime
    assert entry.runtime_data is runtime


async def test_zone_dropdown_lists_named_zones_and_defaults_home(hass):
    from custom_components.lost_pet_watch.config_flow import zone_options

    hass.states.async_set(
        "zone.home", "Home", {"latitude": 50.1, "longitude": 8.7, "friendly_name": "Home"}
    )
    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    options = zone_options(hass)
    assert options["zone.home"].startswith("Home (")
    assert options["zone.work"].startswith("Office (")


async def test_zone_dropdown_shows_readable_addresses(hass, monkeypatch):
    from custom_components.lost_pet_watch import config_flow

    hass.states.async_set(
        "zone.home",
        "Home",
        {
            "latitude": 50.1,
            "longitude": 8.7,
            "friendly_name": "Home",
            "address": "Main Street 1, 63067 Offenbach",
        },
    )
    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    lookup = AsyncMock(return_value="Office Road 2, 63067 Offenbach")
    monkeypatch.setattr(config_flow, "async_address_label", lookup)

    options = await config_flow.async_zone_options(hass)

    assert options == {
        "zone.home": "Home · Main Street 1, 63067 Offenbach",
        "zone.work": "Office · Office Road 2, 63067 Offenbach",
    }
    lookup.assert_awaited_once_with(hass, 50.2, 8.8)


async def test_invalid_zone_coordinates_do_not_break_the_dropdown(hass):
    from custom_components.lost_pet_watch.config_flow import zone_options

    hass.states.async_set("zone.invalid", "Invalid", {"latitude": float("nan"), "longitude": 8})
    hass.states.async_set("zone.broken", "Broken", {"latitude": "bad", "longitude": 8})
    hass.states.async_set("zone.boolean", "Boolean", {"latitude": True, "longitude": 8})
    hass.states.async_set("zone.outside", "Outside", {"latitude": 91, "longitude": 8})
    assert zone_options(hass) == {"__home__": "Home"}


async def test_zone_address_timeout_keeps_every_zone_selectable(hass, monkeypatch):
    from custom_components.lost_pet_watch import config_flow

    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    monkeypatch.setattr(
        config_flow, "async_address_label", AsyncMock(side_effect=asyncio.TimeoutError)
    )
    options = await config_flow.async_zone_options(hass)
    assert options["zone.work"].startswith("Office (")


async def test_zone_address_budget_does_not_delay_large_setup_forms(hass, monkeypatch):
    from custom_components.lost_pet_watch import config_flow

    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Work"}
    )
    lookup = AsyncMock(return_value="Office Road 2")
    monkeypatch.setattr(config_flow, "async_address_label", lookup)
    monkeypatch.setattr(config_flow, "_ZONE_LABEL_BUDGET_SECONDS", 0)
    assert (await config_flow.async_zone_options(hass))["zone.work"].startswith("Work (")
    lookup.assert_not_awaited()


async def test_config_flow(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"zone_entity_id": "__home__", "radius_km": 13},
    )
    assert result["errors"] == {"radius_km": "invalid_radius"}


async def test_config_entry_title_uses_selected_zone_name_and_place(
    hass, enable_custom_integrations, client, monkeypatch
):
    from custom_components.lost_pet_watch import config_flow

    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    monkeypatch.setattr(
        config_flow, "async_place_label", AsyncMock(return_value="63067 Offenbach am Main")
    )
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], {"zone_entity_id": "zone.work", "radius_km": 20}
    )
    assert result["type"] == "create_entry"
    assert result["title"] == "TASSO Lost Pet Watch · Office · 63067 Offenbach am Main"
    assert result["data"]["latitude"] == 50.2
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(result["result"].entry_id)


async def test_existing_coordinate_title_is_upgraded_to_its_zone_name(
    hass, enable_custom_integrations, client
):
    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="TASSO 50.200, 8.800",
        data={
            "latitude": 50.2,
            "longitude": 8.8,
            "postal_code_or_city": "63067 Offenbach am Main",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.title == "TASSO Lost Pet Watch · Office · 63067 Offenbach am Main"
    assert get_area_device(dr.async_get(hass), entry.entry_id).name == entry.title
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_existing_display_title_is_rebranded(hass, enable_custom_integrations, client):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="TASSO e.V. · Home · 12345 Sampletown",
        data={"latitude": 50.1, "longitude": 8.7},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.title == "TASSO Lost Pet Watch · Home · 12345 Sampletown"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_previous_lost_pet_watch_title_gets_tasso_prefix(
    hass, enable_custom_integrations, client
):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Lost Pet Watch · Home · 12345 Sampletown",
        data={"latitude": 50.1, "longitude": 8.7},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.title == "TASSO Lost Pet Watch · Home · 12345 Sampletown"
    assert get_area_device(dr.async_get(hass), entry.entry_id).name == entry.title
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_success_duplicate_and_options_flow(hass, client):
    values = {"zone_entity_id": "__home__", "radius_km": 20}
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], values)
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    entry = result["result"]
    duplicate = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    duplicate = await hass.config_entries.flow.async_configure(duplicate["flow_id"], values)
    assert duplicate["reason"] == "already_configured"
    options = await hass.config_entries.options.async_init(entry.entry_id)
    assert options["type"] == "form"
    options = await hass.config_entries.options.async_configure(
        options["flow_id"], {"radius_km": 13}
    )
    assert options["errors"]["radius_km"] == "invalid_radius"
    options = await hass.config_entries.options.async_configure(
        options["flow_id"], {"latitude": 50.1, "longitude": 8.7, "radius_km": 30}
    )
    assert options["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.options["radius_km"] == 30
    # Moving an existing area must free its old coordinates/filter combination.
    original = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    original = await hass.config_entries.flow.async_configure(original["flow_id"], values)
    assert original["type"] == "create_entry"
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(original["result"].entry_id)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_options_filter_form_can_save_and_clear_all(hass, enable_custom_integrations, client):
    """The frontend rejects empty values for required selects before posting."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"latitude": 50.1, "longitude": 8.7, "species": "", "sex": ""},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    async def open_filters():
        form = await hass.config_entries.options.async_init(entry.entry_id)
        assert form["type"] == "form"
        fields = {
            key.schema: (key, validator.container)
            for key, validator in form["data_schema"].schema.items()
            if key.schema in ("species", "sex")
        }
        assert fields.keys() == {"species", "sex"}
        return form["flow_id"], fields

    async def submit(flow_id, expected, **values):
        result = await hass.config_entries.options.async_configure(flow_id, values)
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        assert {key: entry.options[key] for key in expected} == expected

    flow_id, fields = await open_filters()
    all_values = {name: key.default() for name, (key, _) in fields.items()}
    for name, (key, choices) in fields.items():
        assert isinstance(key, vol.Required)
        assert all_values[name] != ""
        assert "" not in choices
        assert choices[all_values[name]] == "All"
    cleared = {"species": "", "sex": ""}
    await submit(flow_id, cleared, **all_values)

    flow_id, _ = await open_filters()
    selected = {"species": "2", "sex": "3"}
    await submit(flow_id, selected, **selected)

    flow_id, fields = await open_filters()
    assert {name: key.default() for name, (key, _) in fields.items()} == selected
    await submit(flow_id, cleared, **all_values)

    flow_id, fields = await open_filters()
    assert {name: key.default() for name, (key, _) in fields.items()} == all_values
    hass.config_entries.options.async_abort(flow_id)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_update_failure_recovery_and_marker_removal(hass, client):
    from dataclasses import replace

    from lost_pet_watch_api import TassoConnectionError

    from custom_components.lost_pet_watch.diagnostics import async_get_config_entry_diagnostics

    entry = MockConfigEntry(domain=DOMAIN, data={"latitude": 50.1, "longitude": 8.7})
    entry.add_to_hass(hass)
    events = []
    hass.bus.async_listen(DOMAIN + "_new_report", events.append)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = hass.data[DOMAIN][entry.entry_id]
    original = coordinator.data
    marker = hass.states.async_all("geo_location")[0].entity_id
    client.search_missing_pets.side_effect = TassoConnectionError("offline")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not coordinator.last_update_success and coordinator.data is original
    assert hass.states.get(marker).state == "unavailable"
    client.search_missing_pets.side_effect = None
    new = replace(client.get_report.return_value, snr="S1000002", latitude=None, longitude=None)
    client.get_report.return_value = new
    client.search_missing_pets.return_value = SearchSnapshot(
        (new,), datetime.now(timezone.utc), 1, True, 1
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not hass.states.async_all("geo_location")
    devices = dr.async_get(hass)
    assert get_pet_device(devices, entry.entry_id, "S1000001") is None
    regional_pet = get_pet_device(devices, entry.entry_id, "S1000002")
    assert regional_pet is not None
    regional_entries = er.async_entries_for_device(er.async_get(hass), regional_pet.id)
    assert {item.domain for item in regional_entries} == {"sensor"}
    assert len(events) == 1 and events[0].data["snr"] == new.snr
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["matching_count"] == 1 and "latitude" not in str(diagnostics)
    client.search_missing_pets.return_value = SearchSnapshot(
        (), datetime.now(timezone.utc), 0, True, 1
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert any(s.state == "0" for s in hass.states.async_all("sensor"))
    assert get_pet_device(devices, entry.entry_id, "S1000002") is None
    assert await hass.config_entries.async_unload(entry.entry_id)
    from custom_components.lost_pet_watch import async_remove_entry

    await async_remove_entry(hass, entry)


async def test_helpers_and_errors(hass, client):
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.lost_pet_watch.services import async_register_services

    entry = MockConfigEntry(domain=DOMAIN, data={"latitude": 50.1, "longitude": 8.7})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    async_register_services(hass)
    events = []
    hass.bus.async_listen(DOMAIN + "_action_result", events.append)
    for name, data in [
        ("sighting_draft", {"snr": "S1000001", "location_note": "Park"}),
        ("get_report", {"snr": "S1000001", "entry_id": entry.entry_id}),
    ]:
        await hass.services.async_call(DOMAIN, name, data, blocking=True)
    await hass.async_block_till_done()
    # Home Assistant may dispatch service events in a different order between releases.
    results = {event.data["action"]: event.data["result"] for event in events}
    assert len(events) == 2
    assert set(results) == {"sighting_draft", "get_report"}
    assert results["sighting_draft"]["submitted"] is False
    assert results["get_report"]["snr"] == "S1000001"
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN, "sighting_draft", {"snr": "bad", "location_note": "Park"}, blocking=True
        )
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "get_report", {"snr": "S1000001", "entry_id": "missing"}, blocking=True
        )
    import inspect

    if "return_response" in inspect.signature(hass.services.async_call).parameters:
        result = await hass.services.async_call(
            DOMAIN,
            "validate_identifier",
            {"kind": "tkn", "identifier": "40001"},
            blocking=True,
            return_response=True,
        )
        assert result["syntax_valid"] and not result["register_verified"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_notifications_and_delivery_failure(hass, client, caplog):
    from dataclasses import replace

    from homeassistant.exceptions import HomeAssistantError

    from custom_components.lost_pet_watch.domain.profile import SearchProfile
    from custom_components.lost_pet_watch.infrastructure.notifications import notify

    profile = SearchProfile.from_mapping(
        {
            "latitude": 50.1,
            "longitude": 8.7,
            "persistent_notifications": True,
            "notify_service": "notify.phone",
        }
    )
    report = replace(
        client.get_report.return_value, image_urls=("https://www.tasso.net/p.png",), distance_km=2
    )
    received = []

    async def receive(call):
        received.append(call.data)

    hass.services.async_register("notify", "phone", receive)
    hass.services.async_register("persistent_notification", "create", receive)
    await notify(hass, "test", profile, report)
    assert len(received) == 2 and received[1]["data"]["image"] == report.primary_image_url

    async def fail(call):
        raise HomeAssistantError("Unavailable target")

    hass.services.async_register("notify", "phone", fail)
    await notify(hass, "test", profile, report)
    assert "Could not deliver" in caplog.text


async def test_storage_invalid_and_failed_unload(hass, client):
    from custom_components.lost_pet_watch import async_unload_entry
    from custom_components.lost_pet_watch.infrastructure.history import HistoryStore

    with patch("homeassistant.helpers.storage.Store.async_load", return_value=[]):
        assert await HistoryStore(hass, "invalid").load() == {}
    entry = MockConfigEntry(domain=DOMAIN, data={"latitude": 50.1, "longitude": 8.7})
    with patch.object(hass.config_entries, "async_unload_platforms", return_value=False):
        assert not await async_unload_entry(hass, entry)


async def test_image_entity(hass, client):
    from custom_components.lost_pet_watch.infrastructure.compat import platforms

    if "image" not in platforms():
        return
    from dataclasses import replace

    from custom_components.lost_pet_watch.application.monitor import SearchMonitor
    from custom_components.lost_pet_watch.coordinator import TassoCoordinator
    from custom_components.lost_pet_watch.domain.profile import SearchProfile
    from custom_components.lost_pet_watch.image import TassoImage

    profile = SearchProfile.from_mapping({"latitude": 50.1, "longitude": 8.7})
    history = AsyncMock()
    history.load.return_value = {}
    entry = MockConfigEntry(domain=DOMAIN)
    coordinator = TassoCoordinator(hass, entry, SearchMonitor(client, history, profile))
    coordinator.data = await coordinator.monitor.refresh(date.today())
    image = TassoImage(coordinator)
    assert image.image_last_updated == coordinator.data.fetched_at
    assert image.image_url is None and not image.available
    report = replace(coordinator.data.reports[0], image_urls=("https://www.tasso.net/p.png",))
    coordinator.data = replace(coordinator.data, reports=(report,))
    assert image.image_url == report.primary_image_url and image.available
    with patch.object(image, "async_write_ha_state"):
        image._cached_image = object()
        image._handle_coordinator_update()
        assert image._cached_image is None


async def test_manual_refresh_success_and_failure(hass, client):
    from homeassistant.exceptions import HomeAssistantError
    from lost_pet_watch_api import TassoConnectionError

    entry = MockConfigEntry(domain=DOMAIN, data={"latitude": 50.1, "longitude": 8.7})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.services.async_call(DOMAIN, "refresh", {"entry_id": entry.entry_id}, blocking=True)
    assert client.search_missing_pets.await_count == 2
    client.search_missing_pets.side_effect = TassoConnectionError("offline")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "refresh", {"entry_id": entry.entry_id}, blocking=True
        )
    client.get_report.side_effect = TassoConnectionError("offline")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "get_report", {"entry_id": entry.entry_id, "snr": "S1000001"}, blocking=True
        )
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_setup_rejects_zone_removed_during_flow(hass):
    hass.states.async_set(
        "zone.work", "Work", {"latitude": 50.2, "longitude": 8.8, "friendly_name": "Office"}
    )
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    hass.states.async_remove("zone.work")
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"zone_entity_id": "zone.work", "radius_km": 20}
    )
    assert result["errors"] == {"zone_entity_id": "invalid_zone"}
