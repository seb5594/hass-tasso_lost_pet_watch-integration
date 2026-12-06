"""Create map markers only for coordinates actually supplied by TASSO e.V."""

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from lost_pet_watch_api import distance_km

from .const import LEGACY_DOMAIN
from .coordinator import TassoCoordinator
from .devices import async_remove_pet_device_if_empty, pet_device_info
from .identity import entity_identity
from .infrastructure.compat import runtime


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = runtime(hass, entry)
    entities: dict[str, TassoLocation] = {}

    def update():
        if not coordinator.last_update_success:
            return
        reports = {r.snr: r for r in coordinator.data.reports if r.has_coordinates}
        removed = [entities.pop(snr) for snr in set(entities) - set(reports)]
        for entity in removed:
            hass.async_create_task(remove(entity))
        added = [TassoLocation(coordinator, snr) for snr in set(reports) - set(entities)]
        entities.update({entity.snr: entity for entity in added})
        async_add_entities(added)

    async def remove(entity):
        await entity.async_remove()
        registry = er.async_get(hass)
        if entity.entity_id and registry.async_get(entity.entity_id):
            registry.async_remove(entity.entity_id)
        async_remove_pet_device_if_empty(hass, entry, entity.snr)

    entry.async_on_unload(coordinator.async_add_listener(update))
    update()


class TassoLocation(CoordinatorEntity[TassoCoordinator], GeolocationEvent):
    @property
    def source(self):
        # Keep the geo-location source so existing map cards stay connected.
        return LEGACY_DOMAIN

    _attr_unit_of_measurement = "km"
    _attr_icon = "mdi:paw"

    def __init__(self, coordinator, snr):
        super().__init__(coordinator)
        self.snr = snr
        self._attr_unique_id = f"{entity_identity(coordinator.entry)}_{snr}"
        self._report = coordinator.data.by_snr[snr]

    @property
    def report(self):
        return self.coordinator.data.by_snr.get(self.snr, self._report)

    @property
    def name(self):
        return f"{self.report.name} ({self.snr})"

    @property
    def device_info(self):
        return pet_device_info(self.coordinator.hass, self.coordinator.entry, self.report)

    @property
    def latitude(self):
        return self.report.latitude

    @property
    def longitude(self):
        return self.report.longitude

    @property
    def distance(self):
        return distance_km(
            self.hass.config.latitude, self.hass.config.longitude, self.latitude, self.longitude
        )

    @property
    def extra_state_attributes(self):
        return self.report.to_dict()

    @property
    def entity_picture(self):
        return self.report.primary_image_url
