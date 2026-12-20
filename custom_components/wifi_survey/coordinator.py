"""Polls the WiFi Survey app."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Summary, WifiSurveyClient, WifiSurveyError
from .const import DOMAIN, SCAN_INTERVAL_MINUTES

_LOGGER = logging.getLogger(__name__)


class WifiSurveyCoordinator(DataUpdateCoordinator[Summary]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: WifiSurveyClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN,
                         update_interval=timedelta(minutes=SCAN_INTERVAL_MINUTES))
        self.client = client

    async def _async_update_data(self) -> Summary:
        try:
            return await self.client.summary()
        except WifiSurveyError as e:
            raise UpdateFailed(str(e)) from e

    async def async_start_measurement(self, scan: bool = True) -> dict:
        try:
            result = await self.client.start_measurement(scan)
        except WifiSurveyError as e:
            raise HomeAssistantError(f"Measurement failed: {e}") from e
        await self.async_request_refresh()
        return result
