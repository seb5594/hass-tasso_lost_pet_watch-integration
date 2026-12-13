"""Keep old installations working while moving to the TASSO Lost Pet Watch domain."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.lost_pet_watch.const import DOMAIN, LEGACY_DOMAIN, LEGACY_ENTRY_ID
from custom_components.lost_pet_watch.domain.profile import SearchProfile
from custom_components.lost_pet_watch.identity import device_identity, entity_identity
from custom_components.lost_pet_watch.infrastructure.history import HistoryStore
from custom_components.lost_pet_watch.migration import (
    LegacyMigration,
    _remove_legacy_component,
    async_cleanup_legacy_component,
    async_finish_migration,
    async_prepare_migration,
    async_rollback_migration,
    unmigrated_entries,
)


def _legacy_entry(hass, *, entry_id="legacy123", options=None):
    entry = MockConfigEntry(
        domain=LEGACY_DOMAIN,
        entry_id=entry_id,
        title="Old search area",
        data={"latitude": 50.1, "longitude": 8.7},
        options=options or {"radius_km": 20},
    )
    entry.add_to_hass(hass)
    return entry


async def _start_import(hass, legacy_entry):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    if result["type"] == "menu":
        assert result["step_id"] == "user"
        assert "import_legacy" in result["menu_options"]
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "import_legacy"}
        )
    else:
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"setup_mode": "import_legacy"}
        )
    assert result["type"] == "form"
    assert result["step_id"] == "import_legacy"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"legacy_entry_id": legacy_entry.entry_id}
    )


async def test_import_preserves_search_options_history_and_first_run_baseline(hass, client):
    """Importing never repeats alerts for pets already known by the previous integration."""
    old_entry = _legacy_entry(hass)
    old_profile = SearchProfile.from_mapping({**old_entry.data, **old_entry.options})
    old_store = Store(hass, 1, f"{LEGACY_DOMAIN}.{old_entry.entry_id}")
    baseline = {
        "fingerprint": old_profile.fingerprint,
        "known": {client.get_report.return_value.snr: dt_util.now().date().isoformat()},
    }
    await old_store.async_save(baseline)
    old_service = AsyncMock()
    hass.services.async_register(LEGACY_DOMAIN, "refresh", old_service)
    new_events = []
    hass.bus.async_listen(f"{DOMAIN}_new_report", new_events.append)

    result = await _start_import(hass, old_entry)

    assert result["type"] == "create_entry"
    new_entry = result["result"]
    assert new_entry.domain == DOMAIN
    assert new_entry.title == "TASSO Lost Pet Watch · Old search area"
    assert new_entry.data[LEGACY_ENTRY_ID] == old_entry.entry_id
    assert new_entry.data["latitude"] == old_entry.data["latitude"]
    assert new_entry.options == old_entry.options
    await hass.async_block_till_done()

    assert hass.config_entries.async_get_entry(old_entry.entry_id) is None
    assert await HistoryStore(hass, new_entry.entry_id).load() == baseline
    assert new_events == []
    assert unmigrated_entries(hass) == []
    client.search_missing_pets.reset_mock()
    await hass.services.async_call(
        LEGACY_DOMAIN, "refresh", {"entry_id": new_entry.entry_id}, blocking=True
    )
    client.search_missing_pets.assert_awaited_once()
    old_service.assert_not_awaited()
    assert await hass.config_entries.async_unload(new_entry.entry_id)


async def test_history_import_keeps_new_data_and_ignores_invalid_legacy_data(hass):
    """Existing new history wins, and a malformed legacy value is never copied."""
    current = HistoryStore(hass, "new-entry")
    await current.save({"known": {"new": "today"}})
    old = Store(hass, 1, f"{LEGACY_DOMAIN}.old-entry")
    await old.async_save({"known": {"old": "yesterday"}})
    await current.async_import_legacy("old-entry")
    assert await current.load() == {"known": {"new": "today"}}

    invalid_old = Store(hass, 1, f"{LEGACY_DOMAIN}.invalid-entry")
    await invalid_old.async_save(["unexpected", "list"])
    empty = HistoryStore(hass, "empty-entry")
    await empty.async_import_legacy("invalid-entry")
    assert await empty.load() == {}


async def test_import_keeps_entity_id_and_user_customizations(hass, client):
    """The platform changes, while an existing entity ID and its chosen name remain stable."""
    old_entry = _legacy_entry(hass)
    registry = er.async_get(hass)
    old_entity = registry.async_get_or_create(
        "sensor",
        LEGACY_DOMAIN,
        f"{old_entry.entry_id}_count",
        config_entry=old_entry,
        suggested_object_id="my_existing_pet_count",
    )
    registry.async_update_entity(old_entity.entity_id, name="My chosen name", icon="mdi:cat")
    original_entity_id = old_entity.entity_id

    result = await _start_import(hass, old_entry)
    new_entry = result["result"]
    await hass.async_block_till_done()

    migrated = registry.async_get(original_entity_id)
    assert migrated is not None
    assert migrated.platform == DOMAIN
    assert migrated.config_entry_id == new_entry.entry_id
    assert migrated.unique_id == f"{old_entry.entry_id}_count"
    assert migrated.name == "My chosen name"
    assert migrated.icon == "mdi:cat"
    assert entity_identity(new_entry) == old_entry.entry_id
    assert device_identity(new_entry) == (LEGACY_DOMAIN, old_entry.entry_id)
    assert await hass.config_entries.async_unload(new_entry.entry_id)


async def test_import_menu_only_offers_unmigrated_legacy_entries(hass):
    """Entries already imported are omitted, and normal setup stays a short form."""
    first = _legacy_entry(hass, entry_id="legacy-first")
    _legacy_entry(hass, entry_id="legacy-second")
    imported = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: first.entry_id, "latitude": 50.1, "longitude": 8.7},
    )
    imported.add_to_hass(hass)

    assert [entry.entry_id for entry in unmigrated_entries(hass)] == ["legacy-second"]
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    if flow["type"] == "menu":
        assert "import_legacy" in flow["menu_options"]
    else:
        assert flow["type"] == "form"
        assert flow["step_id"] == "user"


async def test_import_one_area_leaves_other_old_areas_and_folder_alone(
    hass, client, tmp_path, monkeypatch
):
    """The old component stays installed until every old search area has been imported."""
    old_entry = _legacy_entry(hass, entry_id="legacy-first")
    remaining = _legacy_entry(hass, entry_id="legacy-second")
    components = tmp_path / "custom_components"
    legacy_folder = components / LEGACY_DOMAIN
    legacy_folder.mkdir(parents=True)
    (legacy_folder / "manifest.json").write_text(
        json.dumps({"domain": LEGACY_DOMAIN}), encoding="utf-8"
    )
    monkeypatch.setattr(hass.config, "path", lambda *parts: str(tmp_path.joinpath(*parts)))

    result = await _start_import(hass, old_entry)
    await hass.async_block_till_done()

    assert hass.config_entries.async_get_entry(remaining.entry_id) is remaining
    assert legacy_folder.exists()
    assert result["type"] == "create_entry"
    assert await hass.config_entries.async_unload(result["result"].entry_id)


async def test_old_folder_cleanup_requires_no_entries_and_matching_manifest(
    hass, tmp_path, monkeypatch
):
    """Cleanup leaves unrelated files and an unverified folder untouched."""
    components = tmp_path / "custom_components"
    legacy_folder = components / LEGACY_DOMAIN
    legacy_folder.mkdir(parents=True)
    manifest = legacy_folder / "manifest.json"
    manifest.write_text(json.dumps({"domain": "someone_else"}), encoding="utf-8")
    monkeypatch.setattr(hass.config, "path", lambda *parts: str(tmp_path.joinpath(*parts)))

    await async_cleanup_legacy_component(hass)
    assert manifest.exists()

    manifest.write_text(json.dumps({"domain": LEGACY_DOMAIN}), encoding="utf-8")
    old_entry = _legacy_entry(hass)
    await async_cleanup_legacy_component(hass)
    assert legacy_folder.exists()

    await hass.config_entries.async_remove(old_entry.entry_id)
    await async_cleanup_legacy_component(hass)
    assert not legacy_folder.exists()


async def test_old_card_route_defers_folder_cleanup_until_next_start(hass, tmp_path, monkeypatch):
    """The active session's old static route must keep its target file present."""
    components = tmp_path / "custom_components"
    legacy_folder = components / LEGACY_DOMAIN
    legacy_folder.mkdir(parents=True)
    (legacy_folder / "manifest.json").write_text(
        json.dumps({"domain": LEGACY_DOMAIN}), encoding="utf-8"
    )
    hass.data[f"{LEGACY_DOMAIN}_card_registered"] = True
    monkeypatch.setattr(hass.config, "path", lambda *parts: str(tmp_path.joinpath(*parts)))

    await async_cleanup_legacy_component(hass)

    assert legacy_folder.exists()


async def test_prepare_migration_handles_missing_and_wrong_domain_entries(hass):
    """A stale marker or unrelated config entry cannot be treated as an old search."""
    no_marker = MockConfigEntry(domain=DOMAIN, data={"latitude": 50.1, "longitude": 8.7})
    assert await async_prepare_migration(hass, no_marker) is None

    missing = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: "missing", "latitude": 50.1, "longitude": 8.7},
    )
    assert await async_prepare_migration(hass, missing) is None

    unrelated = MockConfigEntry(domain=DOMAIN, entry_id="unrelated")
    unrelated.add_to_hass(hass)
    stale_marker = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: unrelated.entry_id, "latitude": 50.1, "longitude": 8.7},
    )
    assert await async_prepare_migration(hass, stale_marker) is None


async def test_prepare_migration_refuses_to_continue_if_old_entry_cannot_unload(hass, monkeypatch):
    """An active old search remains the owner if Home Assistant cannot stop it."""
    old_entry = _legacy_entry(hass)
    loaded_old_entry = SimpleNamespace(
        entry_id=old_entry.entry_id, domain=LEGACY_DOMAIN, state=ConfigEntryState.LOADED
    )
    new_entry = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: old_entry.entry_id, "latitude": 50.1, "longitude": 8.7},
    )
    unload = AsyncMock(return_value=False)
    monkeypatch.setattr(
        hass.config_entries,
        "async_get_entry",
        lambda entry_id: loaded_old_entry if entry_id == old_entry.entry_id else None,
    )
    monkeypatch.setattr(hass.config_entries, "async_unload", unload)

    with pytest.raises(RuntimeError, match="could not be unloaded"):
        await async_prepare_migration(hass, new_entry)

    unload.assert_awaited_once_with(old_entry.entry_id)
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is loaded_old_entry


async def test_prepare_migration_restarts_old_entry_when_history_copy_fails(hass, monkeypatch):
    """A failed history read does not leave a previously stopped search offline."""
    old_entry = _legacy_entry(hass)
    new_entry = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: old_entry.entry_id, "latitude": 50.1, "longitude": 8.7},
    )
    import_history = AsyncMock(side_effect=OSError("storage is unavailable"))
    restart_old = AsyncMock(return_value=True)
    monkeypatch.setattr(HistoryStore, "async_import_legacy", import_history)
    monkeypatch.setattr(hass.config_entries, "async_setup", restart_old)

    with pytest.raises(OSError, match="storage is unavailable"):
        await async_prepare_migration(hass, new_entry)

    restart_old.assert_awaited_once_with(old_entry.entry_id)


async def test_rollback_restores_old_entity_ids_after_new_setup_fails(hass, monkeypatch):
    """If the replacement fails later, old entities and their custom names are restored."""
    old_entry = _legacy_entry(hass)
    new_entry = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: old_entry.entry_id, "latitude": 50.1, "longitude": 8.7},
    )
    new_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    created = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{old_entry.entry_id}_count",
        config_entry=new_entry,
        suggested_object_id="temporary_count",
    )
    snapshot = {
        "entity_id": "sensor.old_custom_count",
        "domain": "sensor",
        "unique_id": f"{old_entry.entry_id}_count",
        "attributes": {"name": "My old title", "icon": "mdi:cat"},
    }

    async def restart_old(entry_id):
        assert entry_id == old_entry.entry_id
        assert registry.async_get(created.entity_id) is None
        registry.async_get_or_create(
            "sensor",
            LEGACY_DOMAIN,
            f"{old_entry.entry_id}_count",
            config_entry=old_entry,
            suggested_object_id="old_custom_count",
        )
        return True

    restart = AsyncMock(side_effect=restart_old)
    monkeypatch.setattr(hass.config_entries, "async_setup", restart)

    await async_rollback_migration(hass, new_entry, old_entry, (snapshot,))

    restored = registry.async_get("sensor.old_custom_count")
    assert restored is not None
    assert restored.platform == LEGACY_DOMAIN
    assert restored.name == "My old title"
    assert restored.icon == "mdi:cat"
    restart.assert_awaited_once_with(old_entry.entry_id)


async def test_rollback_is_safe_when_old_entry_is_loaded_or_already_removed(hass, monkeypatch):
    old_entry = _legacy_entry(hass)
    new_entry = MockConfigEntry(domain=DOMAIN, data={})
    loaded_old_entry = SimpleNamespace(entry_id=old_entry.entry_id, state=ConfigEntryState.LOADED)
    restart = AsyncMock()
    monkeypatch.setattr(hass.config_entries, "async_setup", restart)
    monkeypatch.setattr(
        hass.config_entries,
        "async_get_entry",
        lambda entry_id: loaded_old_entry if entry_id == old_entry.entry_id else None,
    )

    await async_rollback_migration(hass, new_entry, loaded_old_entry)
    await async_rollback_migration(hass, new_entry, None)
    monkeypatch.setattr(hass.config_entries, "async_get_entry", lambda _: None)
    await async_rollback_migration(hass, new_entry, loaded_old_entry)

    restart.assert_not_awaited()


async def test_finish_migration_keeps_working_entry_if_old_removal_fails(hass, monkeypatch):
    """Old storage is left in place if HA rejects removal of the prior entry."""
    old_entry = _legacy_entry(hass)
    remove = AsyncMock(side_effect=RuntimeError("entry is busy"))
    monkeypatch.setattr(hass.config_entries, "async_remove", remove)
    replacement = MockConfigEntry(domain=DOMAIN, data={})

    await async_finish_migration(hass, replacement, LegacyMigration(old_entry, ()))

    remove.assert_awaited_once_with(old_entry.entry_id)
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is old_entry


def test_legacy_folder_cleanup_rejects_bad_manifests_symlinks_and_remove_errors(
    tmp_path, monkeypatch
):
    """Cleanup only deletes a real legacy integration folder with its expected manifest."""
    from custom_components.lost_pet_watch import migration

    components = tmp_path / "custom_components"
    folder = components / LEGACY_DOMAIN
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text("not-json", encoding="utf-8")
    assert _remove_legacy_component(components) == "unreadable manifest"

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "manifest.json").write_text(json.dumps({"domain": LEGACY_DOMAIN}))
    (folder / "manifest.json").unlink()
    folder.rmdir()
    folder.symlink_to(outside, target_is_directory=True)
    assert _remove_legacy_component(components) == "unsafe path"

    folder.unlink()
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps({"domain": LEGACY_DOMAIN}))
    monkeypatch.setattr(migration.shutil, "rmtree", lambda _: (_ for _ in ()).throw(OSError()))
    assert _remove_legacy_component(components) == "folder could not be removed"


async def test_already_imported_area_is_not_offered_again(hass):
    """A replacement marker hides the old entry and duplicate search config is rejected."""
    old_entry = _legacy_entry(hass)
    replacement = MockConfigEntry(
        domain=DOMAIN,
        data={LEGACY_ENTRY_ID: old_entry.entry_id, "latitude": 50.1, "longitude": 8.7},
    )
    replacement.add_to_hass(hass)
    hass.config.latitude = 50.1
    hass.config.longitude = 8.7

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"zone_entity_id": "__home__", "radius_km": 20}
    )

    assert result["type"] == "abort"
    assert result["reason"] == "already_configured"
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is old_entry


async def test_new_search_menu_bypasses_malformed_legacy_area(hass, client, monkeypatch):
    """A broken old record does not prevent adding a fresh, valid search area."""
    _legacy_entry(hass, options={"radius_km": "not a number"})
    hass.config.latitude = 51.0
    hass.config.longitude = 9.0
    monkeypatch.setattr(
        "custom_components.lost_pet_watch.config_flow.async_zone_options",
        AsyncMock(return_value={"__home__": "Home"}),
    )
    monkeypatch.setattr(
        "custom_components.lost_pet_watch.config_flow.async_place_label",
        AsyncMock(return_value=""),
    )

    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    if flow["type"] == "menu":
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"next_step_id": "new_search"}
        )
    else:
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"setup_mode": "new_search"}
        )
    assert flow["type"] == "form"
    assert flow["step_id"] == "new_search"
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"zone_entity_id": "__home__", "radius_km": 20}
    )

    assert result["type"] == "create_entry"
    assert result["result"].domain == DOMAIN
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(result["result"].entry_id)


async def test_import_rejects_malformed_legacy_profile(hass):
    """Invalid old data produces a clear abort before any setup or network request."""
    old_entry = MockConfigEntry(
        domain=LEGACY_DOMAIN,
        title="Broken old search",
        data={"latitude": 91, "longitude": 8.7},
        options={"radius_km": 20},
    )
    old_entry.add_to_hass(hass)
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    if flow["type"] == "menu":
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"next_step_id": "import_legacy"}
        )
    else:
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"setup_mode": "import_legacy"}
        )
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"legacy_entry_id": old_entry.entry_id}
    )

    assert result["type"] == "abort"
    assert result["reason"] == "legacy_invalid"
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is old_entry


async def test_import_aborts_if_legacy_entry_disappears_before_selection(hass):
    """A stale import menu cannot create a replacement after the old entry was removed."""
    old_entry = _legacy_entry(hass)
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    await hass.config_entries.async_remove(old_entry.entry_id)
    if flow["type"] == "menu":
        result = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"next_step_id": "import_legacy"}
        )
    else:
        result = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"setup_mode": "import_legacy"}
        )
    assert result["type"] == "abort"
    assert result["reason"] == "legacy_not_found"


async def test_import_form_reports_legacy_entry_removed_after_form_loaded(hass, monkeypatch):
    """The import selector returns a form error when an entry vanishes mid-flow."""
    old_entry = _legacy_entry(hass)
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    if flow["type"] == "menu":
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"next_step_id": "import_legacy"}
        )
    else:
        flow = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"setup_mode": "import_legacy"}
        )
    from custom_components.lost_pet_watch import config_flow as config_flow_module

    monkeypatch.setattr(config_flow_module, "unmigrated_entries", lambda _: [old_entry])
    monkeypatch.setattr(type(hass.config_entries), "async_get_entry", lambda _manager, _id: None)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"legacy_entry_id": old_entry.entry_id}
    )

    assert result["type"] == "form"
    assert result["errors"] == {"legacy_entry_id": "legacy_not_found"}


async def test_import_rebrands_legacy_entry_title(hass, client):
    """The first imported config entry carries the new product name."""
    old_entry = _legacy_entry(hass)
    hass.config_entries.async_update_entry(old_entry, title="TASSO e.V. · Home · 12345 Place")

    result = await _start_import(hass, old_entry)

    assert result["type"] == "create_entry"
    assert result["title"] == "TASSO Lost Pet Watch · Home · 12345 Place"
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(result["result"].entry_id)
