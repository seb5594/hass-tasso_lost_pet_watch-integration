"""Expose a dashboard image on HA versions offering the image platform."""

from homeassistant.components.image import ImageEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import TassoCoordinator
from .devices import area_device_info
from .identity import entity_identity
from .infrastructure.compat import runtime


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TassoImage(runtime(hass, entry))])


class TassoImage(CoordinatorEntity[TassoCoordinator], ImageEntity):
    def __init__(self, coordinator):
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, coordinator.hass, verify_ssl=True)
        self._last_url = self.image_url
        self._updated_at = coordinator.data.fetched_at
        self._attr_unique_id = f"{entity_identity(coordinator.entry)}_image"
        self._attr_name = f"{coordinator.entry.title} Latest pet image"

    @property
    def device_info(self):
        return area_device_info(self.coordinator.entry)

    @property
    def image_url(self):
        reports = self.coordinator.data.reports
        return reports[0].primary_image_url if reports else None

    @property
    def image_last_updated(self):
        return self._updated_at

    @property
    def available(self):
        return super().available and bool(self.image_url)

    def _handle_coordinator_update(self):
        # HA's base image cache otherwise keeps the previous pet indefinitely.
        if self.image_url != self._last_url:
            self._cached_image = None
            self._last_url = self.image_url
            self._updated_at = self.coordinator.data.fetched_at
        super()._handle_coordinator_update()
