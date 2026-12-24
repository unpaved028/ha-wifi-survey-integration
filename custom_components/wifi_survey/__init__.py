"""WiFi Survey: sensors and actions for the WiFi Survey app."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WifiSurveyClient
from .const import (
    ATTR_SCAN,
    CONF_ACCESS_KEY,
    CONF_URL,
    DOMAIN,
    SERVICE_START_MEASUREMENT,
)
from .coordinator import WifiSurveyCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BUTTON]

type WifiSurveyConfigEntry = ConfigEntry[WifiSurveyCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: WifiSurveyConfigEntry) -> bool:
    client = WifiSurveyClient(async_get_clientsession(hass), entry.data[CONF_URL], entry.data.get(CONF_ACCESS_KEY))
    coordinator = WifiSurveyCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_START_MEASUREMENT):
        async def start_measurement(call: ServiceCall) -> dict:
            results = {}
            for e in hass.config_entries.async_loaded_entries(DOMAIN):
                results[e.title] = await e.runtime_data.async_start_measurement(call.data[ATTR_SCAN])
            return results

        hass.services.async_register(
            DOMAIN, SERVICE_START_MEASUREMENT, start_measurement,
            schema=vol.Schema({vol.Optional(ATTR_SCAN, default=True): cv.boolean}),
            supports_response=SupportsResponse.OPTIONAL)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WifiSurveyConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
