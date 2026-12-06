"""Keep registry identities stable while a legacy config entry is imported."""

from __future__ import annotations

from .const import LEGACY_DOMAIN, LEGACY_ENTRY_ID


def entity_identity(entry) -> str:
    """Use the prior entry id for entity unique IDs during and after migration."""
    return str(entry.data.get(LEGACY_ENTRY_ID) or entry.entry_id)


def device_identity(entry) -> tuple[str, str]:
    """Keep device identifiers stable for imported entries."""
    if legacy_id := entry.data.get(LEGACY_ENTRY_ID):
        return LEGACY_DOMAIN, str(legacy_id)
    return entry.domain, entry.entry_id
