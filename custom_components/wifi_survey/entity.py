"""Base entity: one device for the app."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import WifiSurveyCoordinator


class WifiSurveyEntity(CoordinatorEntity[WifiSurveyCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: WifiSurveyCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="WiFi Survey", manufacturer="WiFi Survey",
            sw_version=coordinator.data.version, entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.client.url)
