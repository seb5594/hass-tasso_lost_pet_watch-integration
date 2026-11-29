"""Expose the current count and the latest matching pet's profile."""

from aiotasso_tierregister import get_reporting_links
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import TassoCoordinator
from .infrastructure.compat import runtime


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = runtime(hass, entry)
    async_add_entities([TassoSensor(coordinator, kind) for kind in ("count", "latest")])


class TassoSensor(CoordinatorEntity[TassoCoordinator], SensorEntity):
    def __init__(self, coordinator, kind):
        super().__init__(coordinator)
        self.kind = kind
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{kind}"
        self._attr_name = (
            f"{coordinator.entry.title} {'Matching pets' if kind == 'count' else 'Latest pet'}"
        )
        self._attr_icon = "mdi:paw"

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
