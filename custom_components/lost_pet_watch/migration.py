"""Import existing TASSO config entries without editing Home Assistant storage."""

from __future__ import annotations

import inspect
import json
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, LEGACY_DOMAIN, LEGACY_ENTRY_ID
from .infrastructure.history import HistoryStore

_LOGGER = logging.getLogger(__name__)
_REGISTRY_FIELDS = (
    "name",
    "icon",
    "area_id",
    "disabled_by",
    "hidden_by",
    "entity_category",
    "labels",
    "aliases",
)


class EntitySnapshot(TypedDict):
    """Registry identity and user settings captured before replacing an entry."""

    entity_id: str
    domain: str
    unique_id: str
    attributes: dict[str, Any]


@dataclass(frozen=True)
class LegacyMigration:
    """Registry state needed to finish or roll back one imported search."""

    entry: ConfigEntry
    entities: tuple[EntitySnapshot, ...]


def unmigrated_entries(hass):
    """Return old entries that have not yet been imported."""
    imported_ids = {
        entry.data.get(LEGACY_ENTRY_ID)
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(LEGACY_ENTRY_ID)
    }
    return [
        entry
        for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
        if entry.entry_id not in imported_ids
    ]


async def async_prepare_migration(hass, entry):
    """Stop the old runtime, preserve registry settings and copy its history."""
    legacy_id = entry.data.get(LEGACY_ENTRY_ID)
    if not legacy_id:
        return None

    legacy_entry = hass.config_entries.async_get_entry(legacy_id)
    if legacy_entry is None or legacy_entry.domain != LEGACY_DOMAIN:
        return None

    if legacy_entry.state == ConfigEntryState.LOADED:
        if not await hass.config_entries.async_unload(legacy_entry.entry_id):
            raise RuntimeError("The existing TASSO Lost Pet Watch search could not be unloaded")

    registry = er.async_get(hass)
    snapshots: tuple[EntitySnapshot, ...] = tuple(
        {
            "entity_id": str(entity.entity_id),
            "domain": str(entity.domain),
            "unique_id": str(entity.unique_id),
            "attributes": {
                field: getattr(entity, field)
                for field in _REGISTRY_FIELDS
                if getattr(entity, field, None) is not None
            },
        }
        for entity in tuple(registry.entities.values())
        if entity.config_entry_id == legacy_entry.entry_id
    )
    try:
        await HistoryStore(hass, entry.entry_id).async_import_legacy(legacy_entry.entry_id)
    except Exception:
        if legacy_entry.state != ConfigEntryState.LOADED:
            await hass.config_entries.async_setup(legacy_entry.entry_id)
        raise

    for snapshot in snapshots:
        registry.async_remove(snapshot["entity_id"])
    return LegacyMigration(legacy_entry, snapshots)


async def _restore_entity_settings(
    hass, owner_id: str, snapshots: tuple[EntitySnapshot, ...]
) -> None:
    """Restore IDs and user customizations onto entities registered by one domain."""
    registry = er.async_get(hass)
    current = {
        (entity.domain, entity.unique_id): entity
        for entity in tuple(registry.entities.values())
        if entity.config_entry_id == owner_id
    }
    supported = inspect.signature(registry.async_update_entity).parameters
    for snapshot in snapshots:
        entity = current.get((snapshot["domain"], snapshot["unique_id"]))
        if entity is None:
            continue
        updates = {key: value for key, value in snapshot["attributes"].items() if key in supported}
        if "new_entity_id" in supported:
            registry.async_update_entity(
                entity.entity_id,
                new_entity_id=snapshot["entity_id"],
                **updates,
            )


async def async_rollback_migration(
    hass, entry, legacy_entry, snapshots: tuple[EntitySnapshot, ...] = ()
) -> None:
    """Recreate old registry entries and restart the old setup after a failed import."""
    if legacy_entry is None:
        return
    registry = er.async_get(hass)
    for entity in tuple(registry.entities.values()):
        if entity.config_entry_id == entry.entry_id:
            registry.async_remove(entity.entity_id)
    current = hass.config_entries.async_get_entry(legacy_entry.entry_id)
    if current is not None and current.state != ConfigEntryState.LOADED:
        if await hass.config_entries.async_setup(legacy_entry.entry_id):
            await _restore_entity_settings(hass, legacy_entry.entry_id, tuple(snapshots))


async def async_finish_migration(hass, new_entry, migration: LegacyMigration) -> None:
    """Remove the old entry after its replacement has completed setup."""
    try:
        await hass.config_entries.async_remove(migration.entry.entry_id)
    except Exception:  # noqa: BLE001 - keep the working replacement if cleanup fails
        _LOGGER.exception("Could not remove the imported legacy config entry")
        return
    await _restore_entity_settings(hass, new_entry.entry_id, migration.entities)
    await async_cleanup_legacy_component(hass)


def _remove_legacy_component(components: Path) -> str | None:
    """Delete only the verified old component folder after every entry is migrated."""
    legacy_folder = components / LEGACY_DOMAIN
    if not legacy_folder.exists():
        return None
    if legacy_folder.is_symlink() or legacy_folder.resolve().parent != components.resolve():
        return "unsafe path"

    manifest_path = legacy_folder / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "unreadable manifest"
    if manifest.get("domain") != LEGACY_DOMAIN:
        return "manifest does not match"

    try:
        shutil.rmtree(legacy_folder)
    except OSError:
        return "folder could not be removed"
    return None


async def async_cleanup_legacy_component(hass) -> None:
    """Delete only the verified old component folder after every entry is migrated."""
    if hass.config_entries.async_entries(LEGACY_DOMAIN):
        return
    # The old card may already have registered a route to this folder. Let that route
    # finish the current session, then install the new alias and remove the folder at setup.
    if hass.data.get(f"{LEGACY_DOMAIN}_card_registered"):
        return

    components = Path(hass.config.path("custom_components"))
    issue = await hass.async_add_executor_job(_remove_legacy_component, components)
    if issue == "folder could not be removed":
        _LOGGER.warning("Could not remove the old integration folder; it can be deleted manually")
    elif issue:
        _LOGGER.warning("Leaving legacy integration folder in place because of %s", issue)
