"""Translate application failures into HA update failures."""

import logging
from datetime import timedelta

from aiotasso_tierregister import TassoError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .application.monitor import MonitorState, SearchMonitor
from .const import DOMAIN
from .infrastructure.compat import coordinator_options
from .infrastructure.notifications import notify

LOGGER = logging.getLogger(__name__)


class TassoCoordinator(DataUpdateCoordinator[MonitorState]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, monitor: SearchMonitor) -> None:
        self.entry, self.monitor = entry, monitor
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=timedelta(hours=monitor.profile.interval_hours),
            **coordinator_options(entry),
        )

    async def _async_update_data(self) -> MonitorState:
        try:
            state = await self.monitor.refresh(dt_util.now().date())
        except (TassoError, OSError) as error:
            raise UpdateFailed(str(error)) from error
        for report in state.new_reports:
            await notify(self.hass, self.entry.entry_id, self.monitor.profile, report)
        return state
