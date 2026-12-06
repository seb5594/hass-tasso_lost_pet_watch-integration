"""Expose the current count and the latest matching pet's profile."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from lost_pet_watch_api import get_reporting_links

from .coordinator import TassoCoordinator
from .devices import area_device_info, async_remove_pet_device_if_empty, pet_device_info
from .identity import entity_identity
from .infrastructure.compat import runtime


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = runtime(hass, entry)
    async_add_entities([TassoSensor(coordinator, kind) for kind in ("count", "latest")])
    pets: dict[str, TassoPet] = {}

    def update():
        if not coordinator.last_update_success:
            return
        current = {report.snr for report in coordinator.data.reports}
        removed = [pets.pop(snr) for snr in set(pets) - current]
        for entity in removed:
            hass.async_create_task(remove(entity))
        added = [TassoPet(coordinator, snr) for snr in current - set(pets)]
        pets.update({entity.snr: entity for entity in added})
        async_add_entities(added)

    async def remove(entity):
        await entity.async_remove()
        registry = er.async_get(hass)
        if entity.entity_id and registry.async_get(entity.entity_id):
            registry.async_remove(entity.entity_id)
        async_remove_pet_device_if_empty(hass, entry, entity.snr)

    entry.async_on_unload(coordinator.async_add_listener(update))
    update()


class TassoSensor(CoordinatorEntity[TassoCoordinator], SensorEntity):
    def __init__(self, coordinator, kind):
        super().__init__(coordinator)
        self.kind = kind
        self._attr_unique_id = f"{entity_identity(coordinator.entry)}_{kind}"
        self._attr_name = (
            f"{coordinator.entry.title} {'Matching pets' if kind == 'count' else 'Latest pet'}"
        )
        self._attr_icon = "mdi:paw"

    @property
    def device_info(self):
        return area_device_info(self.coordinator.entry)

    @property
    def native_value(self):
        reports = self.coordinator.data.reports
        return len(reports) if self.kind == "count" else (reports[0].snr if reports else None)

    @property
    def extra_state_attributes(self):
        state = self.coordinator.data
        if self.kind == "latest":
            return (
                {
                    **state.reports[0].to_dict(),
                    "reporting_links": get_reporting_links(state.reports[0].snr),
                }
                if state.reports
                else {}
            )
        # Summaries include pets without map coordinates; avoid unbounded full profiles.
        return {
            "last_success": state.fetched_at.isoformat(),
            "source_total": state.source_total,
            "reports": [
                {
                    "snr": r.snr,
                    "name": r.name,
                    "url": r.detail_url,
                    "distance_km": r.distance_km,
                    "image_url": r.primary_image_url,
                }
                for r in state.reports
            ],
        }

    @property
    def entity_picture(self):
        reports = self.coordinator.data.reports
        return reports[0].primary_image_url if self.kind == "latest" and reports else None


class TassoPet(CoordinatorEntity[TassoCoordinator], SensorEntity):
    """One stable sensor makes every current notice a child device, even without coordinates."""

    _attr_icon = "mdi:paw"

    def __init__(self, coordinator, snr):
        super().__init__(coordinator)
        self.snr = snr
        self._attr_unique_id = f"{entity_identity(coordinator.entry)}_{snr}_pet"
        self._report = coordinator.data.by_snr[snr]

    @property
    def report(self):
        return self.coordinator.data.by_snr.get(self.snr, self._report)

    @property
    def name(self):
        return f"{self.report.name or self.report.species or 'Animal'} ({self.snr})"

    @property
    def native_value(self):
        return "missing"

    @property
    def device_info(self):
        return pet_device_info(self.coordinator.hass, self.coordinator.entry, self.report)

    @property
    def extra_state_attributes(self):
        return {**self.report.to_dict(), "reporting_links": get_reporting_links(self.snr)}

    @property
    def entity_picture(self):
        return self.report.primary_image_url
